"""ResourceScannerClient の単体テスト."""

from reporter.agents.resource_scanner import ResourceScannerClient


def _make_resource_data(
    ocid: str = "ocid1.instance.oc1.ap-tokyo-1.aaaaaa01",
    display_name: str = "web-server-01",
    resource_type: str = "Instance",
    service: str = "COMPUTE",
    lifecycle_state: str = "RUNNING",
    compartment_id: str = "ocid1.compartment.oc1..aaaaaa",
) -> dict:
    """テスト用リソースデータ辞書を作成する."""
    return {
        "ocid": ocid,
        "display_name": display_name,
        "resource_type": resource_type,
        "service": service,
        "lifecycle_state": lifecycle_state,
        "compartment_id": compartment_id,
    }


class TestResourceScannerClient:
    """ResourceScannerClient のパースロジックのテスト."""

    def setup_method(self) -> None:
        """テスト用クライアントを作成する."""
        self.client = ResourceScannerClient(base_url="http://localhost:8080")

    def test_正常なリソースデータをパースできる(self) -> None:
        data = {"resources": [_make_resource_data()]}
        resources = self.client._parse_resources(data)

        assert len(resources) == 1
        assert resources[0].ocid == "ocid1.instance.oc1.ap-tokyo-1.aaaaaa01"
        assert resources[0].display_name == "web-server-01"
        assert resources[0].resource_type == "Instance"
        assert resources[0].service == "COMPUTE"
        assert resources[0].lifecycle_state == "RUNNING"
        assert resources[0].compartment_id == "ocid1.compartment.oc1..aaaaaa"

    def test_空のリソースリストをパースできる(self) -> None:
        data: dict = {"resources": []}
        resources = self.client._parse_resources(data)

        assert resources == []

    def test_不正なリソースデータはスキップされる(self) -> None:
        data = {
            "resources": [
                _make_resource_data(),
                {"invalid_field": "bad_data"},
                _make_resource_data(
                    ocid="ocid1.dbsystem.oc1.ap-tokyo-1.aaaaaa02",
                    display_name="db-01",
                    resource_type="DbSystem",
                    service="DATABASE",
                    lifecycle_state="AVAILABLE",
                ),
            ]
        }
        resources = self.client._parse_resources(data)

        assert len(resources) == 2
        assert resources[0].display_name == "web-server-01"
        assert resources[1].display_name == "db-01"

    def test_複数リソースを正しくパースできる(self) -> None:
        data = {
            "resources": [
                _make_resource_data(
                    ocid="ocid1.instance.oc1.ap-tokyo-1.aaaaaa01",
                    display_name="web-server-01",
                    service="COMPUTE",
                    lifecycle_state="RUNNING",
                ),
                _make_resource_data(
                    ocid="ocid1.instance.oc1.ap-tokyo-1.aaaaaa02",
                    display_name="batch-server-01",
                    service="COMPUTE",
                    lifecycle_state="STOPPED",
                ),
                _make_resource_data(
                    ocid="ocid1.autonomousdatabase.oc1.ap-tokyo-1.aaaaaa03",
                    display_name="app-db-01",
                    resource_type="AutonomousDatabase",
                    service="DATABASE",
                    lifecycle_state="AVAILABLE",
                ),
            ]
        }
        resources = self.client._parse_resources(data)

        assert len(resources) == 3
        assert resources[0].display_name == "web-server-01"
        assert resources[0].lifecycle_state == "RUNNING"
        assert resources[1].display_name == "batch-server-01"
        assert resources[1].lifecycle_state == "STOPPED"
        assert resources[2].display_name == "app-db-01"
        assert resources[2].service == "DATABASE"
