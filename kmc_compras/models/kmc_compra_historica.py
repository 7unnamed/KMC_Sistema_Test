from odoo import models, fields

class CompraHistorica(models.Model):
    _name = 'kmc.compra.historica'
    _description = 'Historial de Compras'

    tipo = fields.Char(string='Tipo')
    numero = fields.Char(string='Número')
    descripcion = fields.Char(string='Descripción')
    numero_correlativo = fields.Char(string='Número Correlativo del Registro')
    numero_documento = fields.Char(string='Número')
    fecha_emision = fields.Date(string='Fecha de Emisión del Comprobante')
    fecha_vencimiento = fields.Date(string='Fecha de Vencimiento o Pago')
    tipo_comprobante = fields.Char(string='Tipo Comprobante de Pago')
    serie_dependencia = fields.Char(string='Serie o Código de Dependencia Aduanera')
    anio_emision_dua = fields.Char(string='Año de Emisión de la DUA/DSI')
    numero_comprobante = fields.Char(string='Número del Comprobante de Pago o Documento')
    proveedor_tipo_documento = fields.Char(string='Tipo Documento de Identidad del Proveedor')
    proveedor_numero_documento = fields.Char(string='Número Documento de Identidad del Proveedor')
    proveedor_nombre = fields.Char(string='Razón Social del Proveedor')
    base_imponible = fields.Float(string='Base Imponible Operaciones Gravadas', digits=(16, 2))
    igv_gravadas = fields.Float(string='IGV Operaciones Gravadas', digits=(16, 2))
    valor_adquisiciones = fields.Float(string='Valor de las Adquisiciones No Gravadas', digits=(16, 2))
    otros_tributos = fields.Float(string='Otros Tributos y Cargos', digits=(16, 2))
    importe_total = fields.Float(string='Importe Total', digits=(16, 2))
    valor_extranjera = fields.Float(string='Valor en Moneda Extranjera', digits=(16, 2))
    tipo_cambio = fields.Float(string='Tipo de Cambio', digits=(16, 3))
    fecha_referencia = fields.Date(string='Fecha de Referencia del Documento Modificado')
    tipo_referencia = fields.Char(string='Tipo de Referencia del Documento Modificado')
    serie_referencia = fields.Char(string='Serie de Referencia del Documento Modificado')
    numero_referencia = fields.Char(string='Número de Referencia del Documento Modificado')
