# -*- coding: utf-8 -*-

from odoo import api, models, fields
import logging
_logger = logging.getLogger(__name__)

class Partner(models.Model):
    _inherit = 'res.partner'

    nombre_comercial = fields.Char(string='Nombre Comercial')
    referencia = fields.Char(string='Referencia direccion')
    estado = fields.Selection([
        ('activo', 'Activo'),
        ('no_pago', 'No pago'),
        ('bloqueado_deuda', 'Bloqueado por exceso de línea'),
    ], string='Estado', default='activo')
    linea_credito = fields.Float(string='Línea de crédito')
    # email_comercial = fields.Char(string='Correo Electrónico Comercial')
    # email_factura = fields.Char(string='Correo Electrónico Encargado de Recepción Facturas Electrónicas')
    # email_logistica = fields.Char(string='Correo Electrónico Logística')
    invoice_payment_term_id = fields.Many2one(
        comodel_name='account.payment.term',
        string='Plazos de pago',
    )
    es_cliente = fields.Boolean(string='Es cliente')
    es_proveedor = fields.Boolean(string='Es proveedor')
    tipo_forma_pago = fields.Selection(selection=[
        ('contado', 'Contado'),
        ('credito', 'Crédito'),
    ], string='Tipo de pago')
    licencia_conducir = fields.Char(string='Licencia de conducir')
    mensaje = fields.Char(string='Mensaje')
    kmc_forma_pago = fields.Selection(selection=[
        ('efectivo', 'Contado - Efectivo'),
        ('transferencia', 'Contado - Transferencia'),
        ('yape', 'Contado - Yape'),
        ('niubiz', 'Contado - Niubiz'),
        ('credito', 'Crédito'),
        ('letra', 'Letra'),
    ],
        string='Condición de pago',
    )
    persona_contacto = fields.Char(
        string='Persona de contacto',
    )
    unidad_negocio = fields.Char(
        string='Unidad de negocio',
    )
    agencia = fields.Char(
        string='Agencia',
    )
    tipo_entrega = fields.Selection(
        selection=[
            ('directo', 'Directo'),
            ('cd', 'CD'),
            ('agencia', 'Agencia'),
            ('recojo_km', 'Recojo en KMC'),
            ('multi_despacho', 'Multi despacho'),
        ],
        string='Tipo de entrega',
    )
    cumpleanos = fields.Date(
        string='Aniversario / Cumpleaños'
    )
    area_kmc = fields.Selection(
        selection=[
            ('logistica', 'Logística'),
            ('finanzas', 'Finanzas'),
            ('comercial', 'Comercial'),
            ('gerencia', 'Gerencia'),
        ],
        string='Área',
    )

    @api.model
    def fields_view_get(self, view_id=None, view_type='form', toolbar=False, submenu=False):
        res = super().fields_view_get(view_id=view_id, view_type=view_type, toolbar=toolbar, submenu=submenu)
        if not self.env.user.has_group('kmc_custom.crear_contacto_groups'):
            if view_type == 'kanban':
                res['arch'] = res['arch'].replace('<kanban', '<kanban create="false" delete="false"')
            if view_type == 'tree':
                res['arch'] = res['arch'].replace('<tree', '<tree create="false" delete="false"')
            if view_type == 'form':
                res['arch'] = res['arch'].replace('<form', '<form create="false" edit="false" delete="false"', 1)
        return res
