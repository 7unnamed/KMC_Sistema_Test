from odoo import models, fields, api, tools
from odoo.exceptions import RedirectWarning, UserError

class RegistroVentas(models.Model):
    _name = 'kardex.13_1'
    _description = "Registro de Ventas"
    _rec_name = 'nombre_producto'
    _auto = False

    origen = fields.Char('Origen')
    destino = fields.Char('Destino')
    codigo = fields.Char('Cod.Producto')
    nombre_producto = fields.Char('Producto')
    fecha  = fields.Date('Fecha')
    referencia = fields.Char('Glosa')
    tipo = fields.Char('Tipo')
    correlativo = fields.Char('Correlativo')
    serie = fields.Char('Serie')
    numero = fields.Char('Número')
    cantidad  = fields.Float('Cantidad')
    costo_unitario  = fields.Float('Costo Unitario')
    total_costo  = fields.Float('Total Costo')
    

    def init(self):
        tools.drop_view_if_exists(self._cr, 'kardex_13_1')
        self._cr.execute(""" CREATE VIEW kardex_13_1 AS (
            SELECT distinct sml.id,
                        o.name origen,
                        d.name destino,
                        p.default_code codigo,
                        upper(pt.name) nombre_producto ,
                        sm.date fecha,
                        upper(sm.reference)referencia,
                        case when split_part(upper(sm.reference),'/',2) = 'IN' then 'IN'
                            when split_part(upper(sm.reference),'/',2) = 'INT' then 'TRA'
                            when split_part(upper(sm.reference),'/',2) = 'OUT' then 'SAL'
                            when split_part(upper(sm.reference),':',1) like 'INV%' OR upper(sm.reference) like 'CANT%' then 'AJU'
                            else 'AJU' end tipo,
                        coalesce(pk.origin,pk.name)correlativo,
                        split_part(a.ref,'-',1) serie,
                        split_part(a.ref,'-',2) numero,
                        sml.qty_done cantidad,
                        round((pt.list_price/1.18),2)costo_unitario,
                        sml.qty_done * round((pt.list_price/1.18),2)total_costo
                        FROM stock_move_line sml
                        join stock_move sm ON sml.move_id = sm.id
                        join stock_location o on o.id = sml.location_id
                        join stock_location d on d.id = sml.location_dest_id
                        join product_product p on p.id = sml.product_id
                        join product_template pt on pt.id = p.product_tmpl_id
                        left join stock_picking pk on sm.picking_id = pk.id 
                        left join account_move_line a on pk.origin = substr(a.name,1,6) and a.parent_state='posted'

        

        )""")