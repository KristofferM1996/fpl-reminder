"""Makes a package that can be imported in Power Automate: python build.py --team 123456

You write your email address in the Settings box in Power Automate, so it is never in a file here.
"""

import argparse
import json
import uuid
import zipfile
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).parent
NAME = "FPL reminder"
API = "/providers/Microsoft.PowerApps/apis/shared_outlook"


def package(definition):
    """Returns {path: content}. This is the format Power Automate itself exports."""
    flow, api, connection, package_id = (str(uuid.uuid4()) for _ in range(4))
    outlook = {"displayName": "Outlook.com", "iconUri": ""}
    manifest = {
        "schema": "1.0",
        "details": {"displayName": NAME, "description": "An email before every FPL deadline",
                    "createdTime": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.0000000Z"),
                    "packageTelemetryId": package_id, "creator": "N/A", "sourceEnvironment": ""},
        "resources": {
            flow: {"type": "Microsoft.Flow/flows", "suggestedCreationType": "New",
                   "creationType": "Existing, New, Update", "details": {"displayName": NAME},
                   "configurableBy": "User", "hierarchy": "Root", "dependsOn": [api, connection]},
            api: {"id": API, "name": "shared_outlook", "type": "Microsoft.PowerApps/apis",
                  "suggestedCreationType": "Existing", "details": outlook, "configurableBy": "System",
                  "hierarchy": "Child", "dependsOn": []},
            connection: {"type": "Microsoft.PowerApps/apis/connections", "suggestedCreationType": "Existing",
                         "creationType": "Existing", "details": outlook, "configurableBy": "User",
                         "hierarchy": "Child", "dependsOn": [api]},
        },
    }
    content = {
        "name": flow, "id": f"/providers/Microsoft.Flow/flows/{flow}", "type": "Microsoft.Flow/flows",
        "properties": {
            "apiId": "/providers/Microsoft.PowerApps/apis/shared_logicflows", "displayName": NAME,
            "definition": definition,
            "connectionReferences": {"shared_outlook": {"connectionName": "shared-outlook-1", "source": "Embedded",
                                                        "id": API, "tier": "NotSpecified"}},
            "flowFailureAlertSubscribed": False, "isManaged": False},
    }
    folder = f"Microsoft.Flow/flows/{flow}"
    return {
        "manifest.json": manifest,
        "Microsoft.Flow/flows/manifest.json": {"packageSchemaVersion": "1.0", "flowAssets": {"assetPaths": [flow]}},
        f"{folder}/apisMap.json": {"shared_outlook": api},
        f"{folder}/connectionsMap.json": {"shared_outlook": connection},
        f"{folder}/definition.json": content,
    }


def main():
    parser = argparse.ArgumentParser(description="Make a Power Automate package")
    parser.add_argument("--team", type=int, required=True, help="the number in the address of your FPL points page")
    args = parser.parse_args()
    definition = json.loads((HERE / "flow.json").read_text(encoding="utf-8"))
    definition["actions"]["Settings"]["inputs"]["team_id"] = args.team
    path = HERE / "output" / "fpl-reminder.zip"
    path.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as file:
        for name, content in package(definition).items():
            file.writestr(name, json.dumps(content, ensure_ascii=False))
    print(f"Made {path}")


if __name__ == "__main__":
    main()
