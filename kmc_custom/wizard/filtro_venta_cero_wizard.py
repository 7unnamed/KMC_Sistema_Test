# -*- coding: utf-8 -*-

from dateutil.relativedelta import relativedelta

from odoo import fields, models, api

DIAS = 30


class FiltroVentaCeroWizard(models.TransientModel):
    _name = 'filtro.venta.cero.wizard'
    _description = 'Filtro venta cero'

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

    def generar_reporte(self):
        dominio = [('type', '=', 'product')]
        if self.tipo_producto == 'especifico':
            dominio.append(('id', 'in', self.product_ids.ids))
        if self.tipo_categoria == 'especifico':
            dominio.append(('categ_id', 'child_of', self.categoria_ids.ids))
        product_ids = self.env['product.product'].search(dominio)

        vals = []
        for product_id in product_ids:
            sale_order_line_ids = self.env['sale.order.line'].search([
                ('product_id', '=', product_id.id),
                ('order_id.state', 'in', ['sale', 'done']),
            ])

            if sale_order_line_ids:
                sale_order_line_id = sale_order_line_ids.sorted(key=lambda x: x.order_id.date_order, reverse=True)[0]
                if sale_order_line_id.order_id.date_order < fields.Datetime.now() - relativedelta(days=DIAS):
                    vals.append({
                        'fecha': sale_order_line_id.order_id.date_order,
                        'product_id': product_id.id,
                        'cantidad': sale_order_line_id.product_uom_qty,
                        'partner_id': sale_order_line_id.order_id.partner_id.id,
                        'wizard_id': self.id,
                    })
            else:
                vals.append({
                    'fecha': False,
                    'product_id': product_id.id,
                    'cantidad': 0,
                    'partner_id': False,
                    'wizard_id': self.id,
                })

        self.env['reporte.venta.cero.wizard'].sudo().create(vals)
        return {
            'name': 'Reporte venta cero',
            'type': 'ir.actions.act_window',
            'res_model': 'reporte.venta.cero.wizard',
            'view_mode': 'tree',
            'domain': [('wizard_id', '=', self.id)],
            'target': 'main',
        }
