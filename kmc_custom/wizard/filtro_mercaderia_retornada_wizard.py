# -*- coding: utf-8 -*-

from odoo import fields, models, api
from odoo.exceptions import UserError


class FiltroMercaderiaRetornadaWizard(models.TransientModel):
    _name = 'filtro.mercaderia.retornada.wizard'
    _description = 'Filtro mercaderia retornada'

    fch_inicio = fields.Date(string='Fecha inicio')
    fch_fin = fields.Date(string='Fecha fin')
    tipo_producto = fields.Selection(selection=[
        ('todos', 'Todos los productos'),
        ('especifico', 'Productos específicos'),
    ], string='Tipo producto', default='todos')
    product_ids = fields.Many2many(
        comodel_name='product.product',
        string='Productos específicos',
    )
    tipo_categoria = fields.Selection(selection=[
        ('todos', 'Todas las categorias'),
        ('especifico', 'Categorías específicas'),
    ], string='Tipo categoría', default='todos')
    categoria_ids = fields.Many2many(
        comodel_name='product.category',
        string='Categorías específicas',
    )
    tipo_cliente = fields.Selection(selection=[
        ('todos', 'Todas los clientes'),
        ('especifico', 'Clientes específicos'),
    ], string='Tipo cliente', default='todos')
    partner_ids = fields.Many2many(
        comodel_name='res.partner',
        string='Clientes específicos',
    )

    def generar_reporte(self):
        if self.fch_inicio > self.fch_fin:
            raise UserError('La fecha de inicio no puede ser mayor que la fecha fin')

        if self.tipo_producto == 'especifico' or self.tipo_categoria == 'especifico':
            dominio = [('type', '=', 'product')]
            if self.tipo_producto == 'especifico':
                dominio.append(('id', 'in', self.product_ids.ids))
            if self.tipo_categoria == 'especifico':
                dominio.append(('categ_id', 'child_of', self.categoria_ids.ids))
            product_ids = self.env['product.product'].search(dominio)

        query = '''
            select sm.date
                   ,sp.partner_id
                   ,sm.product_id
                   ,sm.product_uom_qty
                   ,pt.list_price
                   ,(sm.product_uom_qty * pt.list_price) as Total
                   ,sp.note
            from stock_move sm
            inner join stock_picking sp on sm.picking_id = sp.id
            inner join product_product pp on sm.product_id = pp.id
            inner join product_template pt on pp.product_tmpl_id = pt.id
            where sm.state = 'done'
                  and sp.incoming = 'incoming2'
                  and sm.date between symmetric %(fch_inicio)s and %(fch_fin)s
        '''

        if self.tipo_producto == 'especifico' or self.tipo_categoria == 'especifico':
            if len(product_ids) == 1:
                query += '''
                          and sm.product_id = {0}
                '''.format(product_ids.id)
            else:
                query += '''
                          and sm.product_id in {0}
                '''.format(tuple(product_ids.ids))

        if self.tipo_cliente == 'especifico':
            if len(self.partner_ids) == 1:
                query += '''
                    and sp.partner_id = {0}
                '''.format(self.partner_ids.id)
            else:
                query += '''
                        and sp.partner_id in {0}
                '''.format(tuple(self.partner_ids.ids))

        query += '''  
            order by sm.date desc, sm.product_id
        '''

        self._cr.execute(query, {
            'fch_inicio': self.fch_inicio,
            'fch_fin': self.fch_fin,
        })

        resultado = self._cr.fetchall()
        vals = []
        for record in resultado:
            vals.append({
                'fecha': record[0],
                'partner_id': record[1],
                'product_id': record[2],
                'cantidad': record[3],
                'precio_unitario': record[4],
                'total': record[5],
                'motivo': record[6],
                'wizard_id': self.id,
            })

        self.env['reporte.mercaderia.retornada.wizard'].sudo().create(vals)
        return {
            'name': 'Reporte mercaderia retornada',
            'type': 'ir.actions.act_window',
            'res_model': 'reporte.mercaderia.retornada.wizard',
            'view_mode': 'tree',
            'domain': [('wizard_id', '=', self.id)],
            'target': 'main',
        }
