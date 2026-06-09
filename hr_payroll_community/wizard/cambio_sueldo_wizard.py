# -*- coding: utf-8 -*-

from dateutil.relativedelta import relativedelta

from odoo import fields, models
from odoo.exceptions import UserError


class CambioSueldoWizard(models.TransientModel):
    _name = 'cambio.sueldo.wizard'

    fecha_inicio = fields.Date(string='Inicio vigencia')
    sueldo = fields.Float(string='Sueldo')
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
    )

    def cambiar_sueldo(self):
        if not self.sueldo:
            raise UserError('El nuevo sueldo debe ser mayor a 0.')
        if self.fecha_inicio > fields.Date.context_today(self):
            raise UserError('No se pueden colocar fechas futuras.')
        contract_id = self.env['hr.contract'].browse(self.env.context.get('contract', False))
        if contract_id:
            sueldo_historico_id = self.env['hr.sueldo.historico'].search([
                ('fecha_inicio', '=', self.fecha_inicio),
                ('contract_id', '=', contract_id.id),
            ])
            if sueldo_historico_id:
                raise UserError('Ya existe un cambio de sueldo para esa fecha.')

            fecha_fin = False
            wage = contract_id.wage

            sueldo_historico_menores_ids = self.env['hr.sueldo.historico'].search([
                ('fecha_inicio', '<', self.fecha_inicio),
                ('contract_id', '=', contract_id.id),
            ], order='fecha_inicio desc', limit=1)
            sueldo_historico_mayores_ids = self.env['hr.sueldo.historico'].search([
                ('fecha_inicio', '>', self.fecha_inicio),
                ('contract_id', '=', contract_id.id),
            ], order='fecha_inicio asc', limit=1)

            if not sueldo_historico_menores_ids and not sueldo_historico_mayores_ids:
                wage = self.sueldo
            elif not sueldo_historico_menores_ids and sueldo_historico_mayores_ids:
                fecha_fin = sueldo_historico_mayores_ids.fecha_inicio - relativedelta(days=1)
            elif sueldo_historico_menores_ids and not sueldo_historico_mayores_ids:
                wage = self.sueldo
                sueldo_historico_menores_ids.fecha_fin = self.fecha_inicio - relativedelta(days=1)
            elif sueldo_historico_menores_ids and sueldo_historico_mayores_ids:
                fecha_fin = sueldo_historico_mayores_ids.fecha_inicio - relativedelta(days=1)

            contract_id.write({
                'wage': wage,
                'sueldo_ids': [(0, 0, {
                    'fecha_inicio': self.fecha_inicio,
                    'fecha_fin': fecha_fin,
                    'sueldo': self.sueldo,
                    'currency_id': self.env.context.get('currency', False),
                    'contract_id': self.env.context.get('contract', False),
                })]
            })
