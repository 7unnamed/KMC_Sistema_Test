# -*- coding: utf-8 -*-

from odoo import fields, models, api

DIAS = 30


class FiltroQuiebreStockWizard(models.TransientModel):
    _name = 'filtro.quiebre.stock.wizard'
    _description = 'Filtro quiebre stock'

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

        query = '''
            select sm.product_id
                   ,sum(sm.product_uom_qty)/%(dias)s as despacho_prom
            from stock_move sm
            inner join stock_picking_type spt on sm.picking_type_id = spt.id
            where sm.state = 'done'
                  and spt.code = 'outgoing'
                  and sm.date > current_date - interval '%(dias)s days'
                  and product_id in %(productos)s
            group by sm.product_id
        '''

        self._cr.execute(query, {
            'dias': DIAS,
            'productos': tuple(product_ids.ids),
        })

        resultado = self._cr.fetchall()
        despachos = {x[0]: x[1] for x in resultado}

        product_ids = self.env['product.product'].browse(despachos.keys())
        quantities = product_ids._compute_quantities_dict(lot_id=None, owner_id=None, package_id=None, from_date=None, to_date=None)
        vals = []
        for product_id in product_ids:
            stock = quantities[product_id.id]['qty_available'] if product_id.id in quantities else 0
            despacho_prom = despachos[product_id.id] if product_id.id in despachos else 0
            if despacho_prom:
                dias = stock / despacho_prom
                if dias < 1:
                    vals.append({
                        'product_id': product_id.id,
                        'stock': stock,
                        'despacho_prom': despacho_prom,
                        'estado': 'quiebre',
                        'wizard_id': self.id,
                    })
                elif 1 <= dias < 46:
                    vals.append({
                        'product_id': product_id.id,
                        'stock': stock,
                        'despacho_prom': despacho_prom,
                        'estado': 'prox_quiebre',
                        'wizard_id': self.id,
                    })
        self.env['reporte.quiebre.stock.wizard'].sudo().create(vals)
        return {
            'name': 'Reporte quiebre de stock',
            'type': 'ir.actions.act_window',
            'res_model': 'reporte.quiebre.stock.wizard',
            'view_mode': 'tree',
            'domain': [('wizard_id', '=', self.id)],
            'target': 'main',
        }
