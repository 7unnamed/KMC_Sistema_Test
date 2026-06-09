# -*- coding: utf-8 -*-

from odoo import fields, models


class CTSWizard(models.TransientModel):
    _name = 'cts.wizard'

    contract_id = fields.Many2one(
        comodel_name='hr.contract',
        string='Contrato',
    )
    name = fields.Char(string='CTS')
    ano_id = fields.Many2one(
        comodel_name='ano',
        string='Año'
    )
    periodo = fields.Selection(selection=[
        ('nov_abr', 'Noviembre - Abril'),
        ('may_oct', 'Mayo - Octubre'),
    ], string='Período')
    fch_deposito = fields.Date(string='Fecha depósito')

    def action_cts(self):
        contract_ids = self.env['hr.contract'].browse(self._context.get('active_ids', []))
        for contract_id in contract_ids:
            cts_id = self.env['cts'].create({
                'contract_id': contract_id.id,
                'ano_id': self.ano_id.id,
                'periodo': self.periodo,
                'fch_deposito': self.fch_deposito,
            })
            cts_id._onchange_fch_deposito()
            cts_id._calculo_cts()


