# -*- coding: utf-8 -*-

from odoo import fields, models, api


class ConfigGastoServicioTercero(models.Model):
    _name = 'config.gasto.servicio.tercero'

    name = fields.Char(
        string='Nombre',
        default='Configuración de gasto de servicio de terceros',
    )
    account_ids = fields.Many2many(
        comodel_name='account.account',
        string='Cuentas',
    )

    def action_config_gasto_servicio_tercero(self):
        action = self.env['ir.actions.actions']._for_xml_id('kmc_custom.config_gasto_servicio_tercero_open_action')
        config_gasto_servicio_tercero_id = self.search([], limit=1)
        if config_gasto_servicio_tercero_id:
            action['res_id'] = config_gasto_servicio_tercero_id.id
        return action

