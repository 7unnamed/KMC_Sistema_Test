# -*- coding: utf-8 -*-

from datetime import datetime
from dateutil.relativedelta import relativedelta

from odoo import api, models, fields


class WizardCumplimientoCuota(models.TransientModel):
    _name = "wizard.cumplimiento.cuota"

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

    def generar_reporte(self):
        fch_inicio = datetime.strptime('{}-01-01 05:00:00'.format(self.ano_id.name), '%Y-%m-%d %H:%M:%S')
        for x in range(1, 13):
            fch_fin = fch_inicio + relativedelta(months=x)
            order_ids = self.env['sale.order'].search([
                ('state', 'in', ['sale', 'done']),
                ('date_order', '>=', fch_inicio + relativedelta(months=x - 1)),
                ('date_order', '<', fch_fin),
            ])
            move_ids = self.env['account.move'].search([
                ('state', '=', 'posted'),
                ('move_type', 'in', ['out_invoice', 'out_refund']),
                ('invoice_date', '>=', (fch_inicio + relativedelta(months=x - 1)).date()),
                ('invoice_date', '<', fch_fin.date()),
            ])
            user_ids = order_ids.mapped('usuario_responsable')
            user_ids |= move_ids.mapped('usuario_responsable')

            for user_id in user_ids:
                order_user_ids = order_ids.filtered(lambda x: x.usuario_responsable == user_id)
                ctd_pedidos = len(order_user_ids)
                total_pedidos = sum(order_user_ids.mapped('amount_untaxed'))
                cuota_id = self.env['cuota.venta.mensual'].search([
                    ('user_id', '=', user_id.id),
                    ('ano_id', '=', self.ano_id.id),
                    ('mes', '=', '{0:02d}'.format((fch_fin - relativedelta(days=1)).month)),
                ])
                move_user_ids = move_ids.filtered(lambda x: x.usuario_responsable == user_id)
                total_facturado = sum(move_user_ids.filtered(
                    lambda o: o.move_type == 'out_invoice'
                ).mapped('amount_untaxed_signed'))
                total_factura_rectificativa = sum(move_user_ids.filtered(
                    lambda o: o.move_type == 'out_refund'
                ).mapped('amount_untaxed_signed'))

                tot_fact = total_facturado + total_factura_rectificativa
                nivel1 = cuota_id.nivel1 if cuota_id else 0
                nivel2 = cuota_id.nivel2 if cuota_id else 0
                nivel3 = cuota_id.nivel3 if cuota_id else 0
                cumplimiento1 = 0
                cumplimiento2 = 0
                cumplimiento3 = 0
                faltante_nivel1 = 0
                faltante_nivel2 = 0
                faltante_nivel3 = 0

                if nivel1:
                    cumplimiento1 = tot_fact * 100 / nivel1
                    if tot_fact > nivel1:
                        # cumplimiento1 = 100
                        faltante_nivel1 = 0
                    else:
                        # cumplimiento1 = tot_fact * 100 / nivel1
                        faltante_nivel1 = nivel1 - tot_fact

                if nivel2:
                    cumplimiento2 = tot_fact * 100 / nivel2
                    if tot_fact > nivel2:
                        # cumplimiento2 = 100
                        faltante_nivel2 = 0
                    else:
                        # cumplimiento2 = tot_fact * 100 / nivel2
                        faltante_nivel2 = nivel2 - tot_fact

                if nivel3:
                    cumplimiento3 = tot_fact * 100 / nivel3
                    if tot_fact > nivel3:
                        # cumplimiento3 = 100
                        faltante_nivel3 = 0
                    else:
                        # cumplimiento3 = tot_fact * 100 / nivel3
                        faltante_nivel3 = nivel3 - tot_fact

                mes = (fch_fin - relativedelta(days=1)).month
                if mes in [1, 2, 3]:
                    trimestre = '1'
                elif mes in [4, 5, 6]:
                    trimestre = '2'
                elif mes in [7, 8, 9]:
                    trimestre = '3'
                else:
                    trimestre = '4'

                self.env['wizard.cumplimiento.cuota.reporte'].create({
                    'wizard_id': self.id,
                    'user_id': user_id.id,
                    'ctd_pedidos': ctd_pedidos,
                    'total_pedidos': total_pedidos,
                    'total_facturado': tot_fact,
                    'total_factura_rectificativa': total_factura_rectificativa,
                    'mes': '{0:02d}'.format(mes),
                    'trimestre': trimestre,
                    'ano_id': self.ano_id.id,
                    'nivel1': nivel1,
                    'nivel2': nivel2,
                    'nivel3': nivel3,
                    'cumplimiento1': cumplimiento1,
                    'cumplimiento2': cumplimiento2,
                    'cumplimiento3': cumplimiento3,
                    'faltante_nivel1': faltante_nivel1,
                    'faltante_nivel2': faltante_nivel2,
                    'faltante_nivel3': faltante_nivel3,
                })


            # for vendedor in order_ids.mapped('usuario_responsable'):
            #     order_vendedor_ids = order_ids.filtered(lambda x: x.usuario_responsable == vendedor)
            #     for equipo_venta in order_vendedor_ids.mapped('team_id'):
            #         order_equipo_venta_ids = order_vendedor_ids.filtered(lambda x: x.team_id == equipo_venta)
            #         if order_equipo_venta_ids:
            #             total_pedidos = sum(order_equipo_venta_ids.mapped('amount_untaxed'))
            #             cuota_id = self.env['cuota.venta.mensual'].search([
            #                 ('user_id', '=', vendedor.id),
            #                 ('ano_id', '=', self.ano_id.id),
            #                 ('mes', '=', '{0:02d}'.format((fch_fin - relativedelta(days=1)).month)),
            #             ])
            #             total_facturado = sum(self.env['account.move'].search([
            #                 ('team_id', '=', equipo_venta.id),
            #                 ('usuario_responsable', '=', vendedor.id),
            #                 ('state', '=', 'posted'),
            #                 ('move_type', 'in', ['out_invoice']),
            #                 ('invoice_date', '>=', (fch_inicio + relativedelta(months=x - 1)).date()),
            #                 ('invoice_date', '<', fch_fin.date()),
            #             ]).mapped('amount_untaxed_signed'))
            #             total_factura_rectificativa = sum(self.env['account.move'].search([
            #                 ('team_id', '=', equipo_venta.id),
            #                 ('usuario_responsable', '=', vendedor.id),
            #                 ('state', '=', 'posted'),
            #                 ('move_type', 'in', ['out_refund']),
            #                 ('invoice_date', '>=', (fch_inicio + relativedelta(months=x - 1)).date()),
            #                 ('invoice_date', '<', fch_fin.date()),
            #             ]).mapped('amount_untaxed_signed'))
            #             tot_fact = total_facturado + total_factura_rectificativa
            #             nivel1 = cuota_id.nivel1 if cuota_id else 0
            #             nivel2 = cuota_id.nivel2 if cuota_id else 0
            #             nivel3 = cuota_id.nivel3 if cuota_id else 0
            #             cumplimiento1 = 0
            #             cumplimiento2 = 0
            #             cumplimiento3 = 0
            #             faltante_nivel1 = 0
            #             faltante_nivel2 = 0
            #             faltante_nivel3 = 0
            #
            #             if nivel1:
            #                 if tot_fact > nivel1:
            #                     cumplimiento1 = 100
            #                     faltante_nivel1 = 0
            #                 else:
            #                     cumplimiento1 = tot_fact * 100 / nivel1
            #                     faltante_nivel1 = nivel1 - tot_fact
            #
            #             if nivel2:
            #                 if tot_fact > nivel2:
            #                     cumplimiento2 = 100
            #                     faltante_nivel2 = 0
            #                 else:
            #                     cumplimiento2 = tot_fact * 100 / nivel2
            #                     faltante_nivel2 = nivel2 - tot_fact
            #
            #             if nivel3:
            #                 if tot_fact > nivel3:
            #                     cumplimiento3 = 100
            #                     faltante_nivel3 = 0
            #                 else:
            #                     cumplimiento3 = tot_fact * 100 / nivel3
            #                     faltante_nivel3 = nivel3 - tot_fact
            #
            #             mes = (fch_fin - relativedelta(days=1)).month
            #             if mes in [1, 2, 3]:
            #                 trimestre = '1'
            #             elif mes in [4, 5, 6]:
            #                 trimestre = '2'
            #             elif mes in [7, 8, 9]:
            #                 trimestre = '3'
            #             else:
            #                 trimestre = '4'
            #
            #             self.env['wizard.cumplimiento.cuota.reporte'].create({
            #                 'wizard_id': self.id,
            #                 'user_id': vendedor.id,
            #                 'team_id': equipo_venta.id,
            #                 'ctd_pedidos': len(order_equipo_venta_ids),
            #                 'total_pedidos': total_pedidos,
            #                 'total_facturado': tot_fact,
            #                 'total_factura_rectificativa': total_factura_rectificativa,
            #                 'mes': '{0:02d}'.format(mes),
            #                 'trimestre': trimestre,
            #                 'ano_id': self.ano_id.id,
            #                 'nivel1': nivel1,
            #                 'nivel2': nivel2,
            #                 'nivel3': nivel3,
            #                 'cumplimiento1': cumplimiento1,
            #                 'cumplimiento2': cumplimiento2,
            #                 'cumplimiento3': cumplimiento3,
            #                 'faltante_nivel1': faltante_nivel1,
            #                 'faltante_nivel2': faltante_nivel2,
            #                 'faltante_nivel3': faltante_nivel3,
            #             })
        return {
            'type': 'ir.actions.act_window',
            'name': 'Reporte Cumplimiento Cuota',
            'res_model': 'wizard.cumplimiento.cuota.reporte',
            'view_mode': 'tree',
            'target': 'main',
            'domain': [('wizard_id', '=', self.id)],
        }
