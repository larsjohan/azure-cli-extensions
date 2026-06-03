# --------------------------------------------------------------------------------------------
# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License. See License.txt in the project root for license information.
# --------------------------------------------------------------------------------------------

from azext_pim._completers import (
    get_eligible_role_completer,
    get_active_role_completer,
)


def load_arguments(self, command):  # pylint: disable=unused-argument

    # ── pim list ──────────────────────────────────────────────────────────────
    with self.argument_context("pim list") as c:
        c.argument(
            "active_only",
            options_list=["--active", "-a"],
            action="store_true",
            help="Show only currently active role assignments.",
        )

    # ── pim activate ──────────────────────────────────────────────────────────
    with self.argument_context("pim activate") as c:
        c.positional(
            "roles",
            nargs="+",
            metavar="ROLE",
            help="One or more eligible role definition names to activate.",
            completer=get_eligible_role_completer,
        )
        c.argument(
            "duration",
            options_list=["--duration", "-d"],
            default="2h",
            help=(
                "Duration for the role assignment (ISO 8601 or shorthand). "
                "Examples: '2h', '1h30m', 'PT2H'. Default: 2h."
            ),
        )
        c.argument(
            "reason",
            options_list=["--reason", "-r"],
            required=True,
            help="Justification for activating the role(s).",
        )

    # ── pim deactivate ────────────────────────────────────────────────────────
    with self.argument_context("pim deactivate") as c:
        c.positional(
            "roles",
            nargs="+",
            metavar="ROLE",
            help="One or more currently active role definition names to deactivate.",
            completer=get_active_role_completer,
        )
