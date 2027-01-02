"""Makes the packages that can be imported in Power Automate: python build.py --team 123456

You write your email address in the Settings box in Power Automate, so it is never in a file here.
"""

import argparse
import json
import uuid
import zipfile
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).parent
API = "/providers/Microsoft.PowerApps/apis/shared_outlook"
FLOWS = {  # file: (definition, name in Power Automate, description, uses Outlook.com)
    "fpl-reminder.zip": ("flow.json", "FPL reminder", "An email before every FPL deadline", True),
    "fpl-app-data.zip": ("app/flow.json", "FPLAppData", "Gives the app the deadline, injuries and fixtures", False),
}


def package(definition, name, description, uses_outlook):
    """Returns {path: content}. This is the format Power Automate itself exports."""
    flow, api, connection, package_id = (str(uuid.uuid4()) for _ in range(4))
    outlook = {"displayName": "Outlook.com", "iconUri": ""}
    manifest = {
        "schema": "1.0",
        "details": {"displayName": name, "description": description,
                    "createdTime": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.0000000Z"),
                    "packageTelemetryId": package_id, "creator": "N/A", "sourceEnvironment": ""},
        "resources": {
            flow: {"type": "Microsoft.Flow/flows", "suggestedCreationType": "New",
                   "creationType": "Existing, New, Update", "details": {"displayName": name},
                   "configurableBy": "User", "hierarchy": "Root",
                   "dependsOn": [api, connection] if uses_outlook else []},
            api: {"id": API, "name": "shared_outlook", "type": "Microsoft.PowerApps/apis",
                  "suggestedCreationType": "Existing", "details": outlook, "configurableBy": "System",
                  "hierarchy": "Child", "dependsOn": []},
            connection: {"type": "Microsoft.PowerApps/apis/connections", "suggestedCreationType": "Existing",
                         "creationType": "Existing", "details": outlook, "configurableBy": "User",
                         "hierarchy": "Child", "dependsOn": [api]},
        },
    }
    if not uses_outlook:
        del manifest["resources"][api], manifest["resources"][connection]
    content = {
        "name": flow, "id": f"/providers/Microsoft.Flow/flows/{flow}", "type": "Microsoft.Flow/flows",
        "properties": {
            "apiId": "/providers/Microsoft.PowerApps/apis/shared_logicflows", "displayName": name,
            "definition": definition,
            "connectionReferences": {"shared_outlook": {"connectionName": "shared-outlook-1", "source": "Embedded",
                                                        "id": API, "tier": "NotSpecified"}}
            if uses_outlook else {},
            "flowFailureAlertSubscribed": True, "isManaged": False},
    }
    folder = f"Microsoft.Flow/flows/{flow}"
    return {
        "manifest.json": manifest,
        "Microsoft.Flow/flows/manifest.json": {"packageSchemaVersion": "1.0", "flowAssets": {"assetPaths": [flow]}},
        f"{folder}/apisMap.json": {"shared_outlook": api} if uses_outlook else {},
        f"{folder}/connectionsMap.json": {"shared_outlook": connection} if uses_outlook else {},
        f"{folder}/definition.json": content,
    }


def team_number(text):
    if not text.isdecimal() or int(text) == 0:
        raise argparse.ArgumentTypeError("the team number must be a whole number above 0")
    return int(text)


def main():
    parser = argparse.ArgumentParser(description="Make a Power Automate package")
    parser.add_argument("--team", type=team_number, required=True,
                        help="the number in the address of your FPL points page")
    args = parser.parse_args()
    folder = HERE / "output"
    folder.mkdir(exist_ok=True)
    for file_name, (source, *details) in FLOWS.items():
        definition = json.loads((HERE / source).read_text(encoding="utf-8"))
        definition["actions"]["Settings"]["inputs"]["team_id"] = args.team
        with zipfile.ZipFile(folder / file_name, "w", zipfile.ZIP_DEFLATED) as file:
            for name, content in package(definition, *details).items():
                file.writestr(name, json.dumps(content, ensure_ascii=False))
        print(f"Made {folder / file_name}")


if __name__ == "__main__":
    main()
