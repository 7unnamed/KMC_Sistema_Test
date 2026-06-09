# -*- coding: utf-8 -*-

from odoo import models, fields, api


class CrmLead(models.Model):
    _inherit = 'crm.lead'

    @api.depends('order_ids')
    def _compute_avance(self):
        for record in self:
            order_ids = record.order_ids
            if not order_ids:
                record.avance = False
            if order_ids.filtered(lambda o: o.state in ['sale', 'done']):
                record.avance = 'pedido'
            if order_ids.filtered(lambda o: o.state in ['draft', 'sent']):
                record.avance = 'cotizacion'

    avance = fields.Selection(selection=[
        ('cotizacion', 'Cotización'),
        ('pedido', 'Pedido'),
    ],
        string='Avance',
        compute='_compute_avance',
    )

    def crm_indicadores(self):
        lead_ids = self.search([
            ('type', '=', 'opportunity'),
        ])
        tot_oportunidad = len(lead_ids)
        oport_cot = len(lead_ids.filtered(
            lambda o: o.order_ids.state in ['draft', 'sent']
        ))
        oport_cot_por = oport_cot * 100 / tot_oportunidad if tot_oportunidad else 0
        oport_ped = len(lead_ids.filtered(
            lambda o: o.order_ids.state in ['sale', 'done']
        ))
        oport_ped_por = oport_ped * 100 / tot_oportunidad if tot_oportunidad else 0

        indicador_id = self.env['wizard.crm.indicador'].create({
            'tot_oportunidad': tot_oportunidad,
            'oport_cot': oport_cot,
            'oport_cot_por': oport_cot_por,
            'oport_ped': oport_ped,
            'oport_ped_por': oport_ped_por,
        })

        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'wizard.crm.indicador',
            'res_id': indicador_id.id,
            'target': 'new',
            'name': 'Indicadores',
        }
