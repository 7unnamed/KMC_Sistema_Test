from odoo import models, fields, api, tools
from odoo.exceptions import RedirectWarning, UserError

class RegistroVentas(models.Model):
    _name = 'diario_general.5_1'
    _description = "Registro de Ventas"
    _rec_name = 'correlativo'
    _auto = False

    correlativo = fields.Char('N° Correlativo/CUO')
    fecha_operacion  = fields.Date('Fecha Operación')
    glosa = fields.Char('Glosa o Descripción operación')
    codigo_tabla_08 = fields.Char('Código Registro')
    nombre_tabla_08 = fields.Char('Libro ó Registro')
    numero_correlativo = fields.Char('N° Correlativo')
    numero_documento = fields.Char('N° Doc')
    p_codigo = fields.Char('Código Cuenta Contable')
    p_denominacion = fields.Char('Denominación Cuenta Contable')
    debe  = fields.Float('Debe')
    haber  = fields.Float('Haber')

    def init(self):
        tools.drop_view_if_exists(self._cr, 'diario_general_5_1')
        self._cr.execute(""" CREATE VIEW diario_general_5_1 AS (
                select a.id,
                'MOS'||a.id correlativo,
                a.date fecha_operacion,
                a.name glosa,
                c8.code codigo_tabla_08,
                c8.name nombre_tabla_08,
                a.move_name numero_correlativo,
                coalesce(a.ref,a.move_name) numero_documento,
                p.code p_codigo,
                p.name p_denominacion,
                a.debit debe,
                a.credit haber
                from account_move_line a
                join account_account p on a.account_id = p.id
                join account_journal j on a.journal_id = j.id 
                join l10n_pe_edi_tab_08 c8 on c8.id = j.tipo_registros  
                where a.parent_state = 'posted'
        )""")