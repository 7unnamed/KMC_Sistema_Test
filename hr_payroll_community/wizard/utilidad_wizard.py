# -*- coding: utf-8 -*-

import math

from num2words import num2words

from odoo import api, models, fields
from odoo.exceptions import UserError

MESES = {
    1: 'ENERO',
    2: 'FEBRERO',
    3: 'MARZO',
    4: 'ABRIL',
    5: 'MAYO',
    6: 'JUNIO',
    7: 'JULIO',
    8: 'AGOSTO',
    9: 'SEPTIEMBRE',
    10: 'OCTUBRE',
    11: 'NOVIEMBRE',
    12: 'DICIEMBRE',
}


class UtilidadWizard(models.TransientModel):
    _name = "utilidad.wizard"
    _description = "Utilidades Wizard"

    def _default_ano(self):
        ano_actual = fields.Datetime.now().year
        ano_id = self.env['ano'].search([
            ('name', '=', str(ano_actual))
        ])
        if not ano_id:
            for x in range(-1, 2):
                ano = str(ano_actual + x)
                nuevo_ano_id = self.env['ano'].search([
                    ('name', '=', ano)
                ])
                if not nuevo_ano_id:
                    nuevo_ano_id = self.env['ano'].create({
                        'name': ano,
                    })
                    if not ano_id and ano_actual == int(ano):
                        ano_id = nuevo_ano_id
        return ano_id

    ano_id = fields.Many2one(
        comodel_name='ano',
        string='Año',
        default=_default_ano,
    )

    def liquidar(self):
        self.env['utilidad'].search([
            ('ano_id', '=', self.ano_id.id),
        ]).unlink()

        payslip_ids = self.env['hr.payslip'].search([
            ('date_to', '>=', '{0}-01-01'.format(self.ano_id.name)),
            ('date_to', '<=', '{0}-12-31'.format(self.ano_id.name)),
        ])

        employee_ids = payslip_ids.mapped('employee_id')

        utilidad_ids = self.env['utilidad']
        base, tasa, fch_emision = utilidad_ids.get_utilidad_cuadro(self.ano_id)
        tot_dias = utilidad_ids.get_tot_dias(payslip_ids)
        fac_dias = utilidad_ids.get_fac_dias(base, tasa, tot_dias)
        tot_rem = utilidad_ids.get_tot_rem(payslip_ids)
        fac_rem = utilidad_ids.get_fac_rem(base, tasa, tot_rem)

        for employee_id in employee_ids:
            utilidad_ids |= self.env['utilidad'].sudo().create({
                'ano_id': self.ano_id.id,
                'employee_id': employee_id.id,
                'tasa_impuesto_renta': self.get_tasa_impuesto_renta(employee_id),
            })

        utilidad_ids.sudo().generar_info(base, tasa, fch_emision, payslip_ids, tot_dias, fac_dias, tot_rem, fac_rem)

    def get_tasa_impuesto_renta(self, employee_id):
        return 0
