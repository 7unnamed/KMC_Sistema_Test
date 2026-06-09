# -*- coding: utf-8 -*-

from odoo import api, models, fields


class WizardCumplimientoCuotaReporte(models.TransientModel):
    _name = "wizard.cumplimiento.cuota.reporte"

    wizard_id = fields.Many2one(
        comodel_name='wizard.cumplimiento.cuota',
        string='Wizard',
    )
    user_id = fields.Many2one(
        comodel_name='res.users',
        string='Usuario responsable',
    )
    team_id = fields.Many2one(
        comodel_name='crm.team',
        string='Equipo de Venta',
    )
    ctd_pedidos = fields.Integer(string='Cantidad Pedidos')
    total_pedidos = fields.Float(string='Total Pedidos')
    total_facturado = fields.Float(string='Total Facturado')
    total_factura_rectificativa = fields.Float(string='Total notas de crédito')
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
    )
    nivel1 = fields.Float(string='Nivel 1')
    cumplimiento1 = fields.Float(string='Cumplimiento 1 (%)')
    faltante_nivel1 = fields.Float(string='Faltante 1')
    nivel2 = fields.Float(string='Nivel 2')
    cumplimiento2 = fields.Float(string='Cumplimiento 2 (%)')
    faltante_nivel2 = fields.Float(string='Faltante 2')
    nivel3 = fields.Float(string='Nivel 3')
    cumplimiento3 = fields.Float(string='Cumplimiento 3 (%)')
    faltante_nivel3 = fields.Float(string='Faltante 3')
    trimestre = fields.Selection(
        [
            ('1', 'ENE - FEB - MAR'),
            ('2', 'ABR - MAY - JUN'),
            ('3', 'JUL - AGO - SEP'),
            ('4', 'OCT - NOV - DIC'),
        ],
        string='Trimestre',
    )

    @api.model
    def fields_get(self, allfields=None, attributes=None):
        res = super().fields_get(allfields, attributes)
        if res.get('create_uid'):
            res['create_uid']['searchable'] = False
            res['create_uid']['sortable'] = False
        if res.get('create_date'):
            res['create_date']['searchable'] = False
            res['create_date']['sortable'] = False
        if res.get('team_id'):
            res['team_id']['searchable'] = False
            res['team_id']['sortable'] = False
        if res.get('id'):
            res['id']['searchable'] = False
            res['id']['sortable'] = False
        if res.get('write_uid'):
            res['write_uid']['searchable'] = False
            res['write_uid']['sortable'] = False
        if res.get('write_date'):
            res['write_date']['searchable'] = False
            res['write_date']['sortable'] = False
        if res.get('wizard_id'):
            res['wizard_id']['searchable'] = False
            res['wizard_id']['sortable'] = False
        return res

    @api.model
    def read_group(self, domain, fields, groupby, offset=0, limit=None, orderby=False, lazy=True):
        res = super(WizardCumplimientoCuotaReporte, self).read_group(domain, fields, groupby, offset=offset, limit=limit, orderby=orderby, lazy=lazy)
        if 'total_facturado' in fields and 'nivel1' in fields and 'nivel2' in fields and 'nivel3' in fields:
            for line in res:
                if line['total_facturado'] > line['nivel1']:
                    line['cumplimiento1'] = 100
                else:
                    if line['nivel1'] > 0:
                        line['cumplimiento1'] = line['total_facturado'] * 100 / line['nivel1']
                    else:
                        line['cumplimiento1'] = 0

                if line['total_facturado'] > line['nivel2']:
                    line['cumplimiento2'] = 100
                else:
                    if line['nivel2'] > 0:
                        line['cumplimiento2'] = line['total_facturado'] * 100 / line['nivel2']
                    else:
                        line['cumplimiento2'] = 0

                if line['total_facturado'] > line['nivel3']:
                    line['cumplimiento3'] = 100
                else:
                    if line['nivel3'] > 0:
                        line['cumplimiento3'] = line['total_facturado'] * 100 / line['nivel3']
                    else:
                        line['cumplimiento3'] = 0

        return res