"""Kubernetes サービスディスカバリによる A2A エージェント自動検出."""

import json
import logging
import subprocess
from dataclasses import dataclass, field

import httpx

logger = logging.getLogger(__name__)

LABEL_ENABLED = "a2a.protocol/enabled"
LABEL_VERSION = "a2a.protocol/version"
ANNOTATION_CARD_PATH = "a2a.protocol/agent-card-path"
ANNOTATION_DESCRIPTION = "a2a.protocol/description"
DEFAULT_CARD_PATH = "/.well-known/agent-card.json"


@dataclass
class DiscoveredAgent:
    """発見されたエージェントの情報."""

    name: str
    namespace: str
    url: str
    card_path: str
    description: str
    port: int
    role: str | None = None
    skills: list[str] = field(default_factory=list)


def discover_agents() -> list[DiscoveredAgent]:
    """Kubernetes クラスタから A2A 対応エージェントを検出する.

    ラベル a2a.protocol/enabled=true を持つ Service を検索し、
    各サービスの接続情報を返す。
    """
    try:
        result = subprocess.run(
            [
                "kubectl",
                "get",
                "svc",
                "--all-namespaces",
                "-l",
                f"{LABEL_ENABLED}=true",
                "-o",
                "json",
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except FileNotFoundError:
        logger.warning("kubectl が見つかりません。サービスディスカバリをスキップします。")
        return []
    except subprocess.TimeoutExpired:
        logger.warning("kubectl がタイムアウトしました。サービスディスカバリをスキップします。")
        return []

    if result.returncode != 0:
        logger.warning("kubectl 実行エラー: %s", result.stderr.strip())
        return []

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        logger.warning("kubectl の出力をパースできません。")
        return []

    agents: list[DiscoveredAgent] = []
    for item in data.get("items", []):
        agent = _parse_service(item)
        if agent is not None:
            agents.append(agent)

    logger.info("%d 個の A2A エージェントを検出しました。", len(agents))
    return agents


def _parse_service(svc: dict) -> DiscoveredAgent | None:
    """Service リソースから DiscoveredAgent を構築する."""
    metadata = svc.get("metadata", {})
    spec = svc.get("spec", {})

    name = metadata.get("name", "")
    namespace = metadata.get("namespace", "default")
    annotations = metadata.get("annotations", {})

    port = _get_port(spec.get("ports", []))
    if port is None:
        logger.warning(
            "サービス %s/%s にポートが定義されていません。スキップします。",
            namespace,
            name,
        )
        return None

    card_path = annotations.get(ANNOTATION_CARD_PATH, DEFAULT_CARD_PATH)
    description = annotations.get(ANNOTATION_DESCRIPTION, "")

    url = f"http://{name}.{namespace}.svc.cluster.local:{port}"

    return DiscoveredAgent(
        name=name,
        namespace=namespace,
        url=url,
        card_path=card_path,
        description=description,
        port=port,
    )


ROLE_NAME_PATTERNS: dict[str, str] = {
    "resource-scanner": "RESOURCE_SCANNER",
    "cost-analyzer": "COST_ANALYZER",
}

ROLE_SKILL_MAP: dict[str, str] = {
    "list-resources": "RESOURCE_SCANNER",
    "cost-report": "COST_ANALYZER",
}


async def resolve_agent_roles(agents: list[DiscoveredAgent]) -> list[DiscoveredAgent]:
    """検出されたエージェントの Agent Card を取得し、役割を識別する."""
    for agent in agents:
        try:
            card = await _fetch_agent_card(agent.url, agent.card_path)
            agent.skills = [s.get("id", "") for s in card.get("skills", [])]
            agent.role = _identify_role(card.get("name", agent.name), agent.skills)
        except Exception as e:
            logger.warning(
                "Agent Card の取得に失敗しました（%s）: %s",
                agent.url,
                e,
            )
            agent.role = _identify_role_by_name(agent.name)
    return agents


async def _fetch_agent_card(base_url: str, card_path: str) -> dict:
    """Agent Card を取得する."""
    url = f"{base_url}{card_path}"
    async with httpx.AsyncClient(timeout=httpx.Timeout(10)) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.json()


def _identify_role(agent_name: str, skill_ids: list[str]) -> str | None:
    """Agent Card の name と skills から役割を識別する."""
    role = _identify_role_by_name(agent_name)
    if role is not None:
        return role

    for skill_id in skill_ids:
        if skill_id in ROLE_SKILL_MAP:
            return ROLE_SKILL_MAP[skill_id]

    logger.warning("エージェント '%s' の役割を識別できません。", agent_name)
    return None


def _identify_role_by_name(agent_name: str) -> str | None:
    """エージェント名から役割を識別する."""
    for pattern, role in ROLE_NAME_PATTERNS.items():
        if pattern in agent_name:
            return role
    return None


def discover_agents_by_role(
    agents: list[DiscoveredAgent],
) -> dict[str, DiscoveredAgent]:
    """役割識別済みエージェントを役割別に整理する.

    Returns:
        役割名をキー、DiscoveredAgent を値とする辞書。
        同一役割のエージェントが複数ある場合は最初のものを使用し警告する。
    """
    role_map: dict[str, DiscoveredAgent] = {}
    for agent in agents:
        if agent.role is None:
            continue
        if agent.role in role_map:
            logger.warning(
                "役割 '%s' のエージェントが複数検出されました。"
                "'%s' を使用し、'%s' をスキップします。",
                agent.role,
                role_map[agent.role].name,
                agent.name,
            )
            continue
        role_map[agent.role] = agent
    return role_map


def _get_port(ports: list[dict]) -> int | None:
    """ポート一覧から A2A 用ポートを取得する."""
    # 名前が 'a2a' のポートを優先
    for p in ports:
        if p.get("name") == "a2a":
            return int(p["port"])
    # なければ最初のポート
    if ports:
        return int(ports[0]["port"])
    return None
