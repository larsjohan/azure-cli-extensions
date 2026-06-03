from knack.help_files import helps

helps["pim"] = """
    type: group
    short-summary: Manage Azure Privileged Identity Management (PIM) role assignments.
"""

helps["pim list"] = """
    type: command
    short-summary: List eligible (and optionally active) PIM role assignments.
    examples:
      - name: List all eligible role assignments
        text: az pim list
      - name: List only currently active role assignments
        text: az pim list --active
"""

helps["pim activate"] = """
    type: command
    short-summary: Activate one or more eligible PIM role assignments.
    examples:
      - name: Activate a single role with a reason
        text: az pim activate "Contributor" --reason "Deploying hotfix"
      - name: Activate multiple roles for 4 hours
        text: >
          az pim activate "Contributor" "Reader"
            --duration 4h
            --reason "Release deployment"
"""

helps["pim deactivate"] = """
    type: command
    short-summary: Deactivate one or more currently active PIM role assignments.
    examples:
      - name: Deactivate a single role
        text: az pim deactivate "Contributor"
      - name: Deactivate multiple roles at once
        text: az pim deactivate "Contributor" "Reader"
"""
