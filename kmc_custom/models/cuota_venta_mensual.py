# -*- coding: utf-8 -*-

import math

from datetime import datetime
from dateutil.relativedelta import relativedelta

from odoo import fields, models, api
from odoo.tools.misc import format_date


class CuotaVentaMensual(models.Model):
    _name = 'cuota.venta.mensual'
    _order = 'user_id, ano_id, mes'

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

    user_id = fields.Many2one(
        comodel_name='res.users',
        string='Vendedor',
    )
    mes = fields.Selection(
        [
            ('01', 'Enero'),
            ('02', 'Febrero'),
            ('03', 'Marzo'),
            ('04', 'Abril'),
            ('05', 'Mayo'),
            ('06', 'Junio'),
            ('07', 'Julio'),
            ('08', 'Agosto'),
            ('09', 'Septiembre'),
            ('10', 'Octubre'),
            ('11', 'Noviembre'),
            ('12', 'Diciembre'),
        ],
        string='Mes',
    )
    ano_id = fields.Many2one(
        comodel_name='ano',
        string='Año',
        default=_default_ano,
    )
    nivel1 = fields.Float(
        string='Nivel 1',
    )
    nivel2 = fields.Float(
        string='Nivel 2',
    )
    nivel3 = fields.Float(
        string='Nivel 3',
    )

    def enviar_correo_cron(self):
        cuota_ids = self.search([])
        fch_actual = fields.Date.context_today(self)
        mes_actual = '{0:02d}'.format(fch_actual.month)
        ano_actual = str(fch_actual.year)
        fch_inicio = datetime.strptime(
            '{0}-{1}-01 05:00:00'.format(ano_actual, mes_actual),
            '%Y-%m-%d %H:%M:%S',
        )
        fch_fin = fch_inicio + relativedelta(months=1)
        for cuota_id in cuota_ids:
            if cuota_id.mes == mes_actual and cuota_id.ano_id.name == ano_actual:
                sale_ids = self.env['sale.order'].search([
                    ('date_order', '>=', fch_inicio),
                    ('date_order', '<', fch_fin),
                    ('user_id', '=', cuota_id.user_id.id),
                    ('state', 'in', ['sale', 'done']),
                ])
                amount_total = sum(sale_ids.mapped('amount_total'))
                body = '''
                    <p>Estimado(a) {0},</p>
                    <p>A continuación se detalle el avance de su cuota de vetnas:</p>
                    <p><strong>Fecha: </strong>{1}</p>
                    <p><strong>Cuota del mes: </strong>{2:02d}</p>
                    <p><strong>Avance de cuota: </strong>{3:02d}</p>
                    <p><strong>% Avance: </strong>{4:02d}%</p>
                '''.format(
                        cuota_id.user_id.partner_id.name,
                        format_date(self.env, fields.Date.to_string(fch_actual)),
                        cuota_id.nivel1,
                        amount_total,
                        self.my_round(amount_total * 100 / cuota_id.nivel1, 2)
                )
                vals = {
                    'subject': 'Avance de cuota de ventas',
                    'body_html': body,
                    'email_to': cuota_id.user_id.partner_id.email,
                    'auto_delete': True,
                    # 'email_from': 'foobar@example.com',
                }

                mail_id = self.env['mail.mail'].sudo().create(vals)
                mail_id.sudo().send()

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)