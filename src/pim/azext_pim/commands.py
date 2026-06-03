from azure.cli.core.commands import CliCommandType


def load_command_table(self, _):
    pim_custom = CliCommandType(operations_tmpl="azext_pim.custom#{}")

    with self.command_group("pim", pim_custom) as g:
        g.command("list", "pim_list")
        g.command("activate", "pim_activate")
        g.command("deactivate", "pim_deactivate")

