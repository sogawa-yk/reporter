"""レポート生成オーケストレーション."""

from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from reporter.models.report import HealthCheckReport

TEMPLATES_DIR = Path(__file__).parent / "templates"


def render_report(report: HealthCheckReport) -> str:
    """HealthCheckReport を Markdown 文字列に変換する."""
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    template = env.get_template("healthcheck.md.j2")
    return template.render(report=report)
