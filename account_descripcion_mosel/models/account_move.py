# Copyright 2015 Agile Business Group sagl (https://www.agilebg.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl)

from odoo import api, models


class AccountMove(models.Model):
    _inherit = "account.move"

    @api.depends("invoice_line_ids.l10n_pe_edi_advance_serie","invoice_line_ids.l10n_pe_edi_advance_number")
    def action_post(self):

        for invoice in self.invoice_line_ids:
         if invoice.l10n_pe_edi_advance_serie:
            invoice.name = invoice.name + "  *** ANTICIPO COMPROBANTE N°" + str(invoice.l10n_pe_edi_advance_serie) + "  -  " + str(invoice.l10n_pe_edi_advance_number) + " *** " 
        super(AccountMove, self).action_post()
