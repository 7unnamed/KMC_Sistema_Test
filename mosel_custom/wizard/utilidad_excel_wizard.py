# -*- coding: utf-8 -*-

from odoo import api, models, fields


class UtilidadExcelWizard(models.TransientModel):
    _inherit = "utilidad.excel.wizard"

    def get_cabeceras(self):
        res = super(UtilidadExcelWizard, self).get_cabeceras()
        res.append([15, 'Tasa IR (%)'])
        res.append([16, 'Retención IR'])
        res.append([17, 'Neto a pagar'])
        return res

    def get_detalle(self, num, payslip_ids, employee_id):
        res = super(UtilidadExcelWizard, self).get_detalle(num, payslip_ids, employee_id)
        res.append([15 + num, 15, employee_id.tasa_impuesto_renta / 100, 'por_style'])
        res.append(['formula', 'Q{0}'.format(16 + num), '=O{0}*P{0}'.format(16 + num), 'num_style'])
        res.append(['formula', 'R{0}'.format(16 + num), '=O{0}-Q{0}'.format(16 + num), 'num_style'])
        return res
