# -*- coding: utf-8 -*-

import base64
import math

import xlrd
import logging

from dateutil.relativedelta import relativedelta

from odoo import api, models, fields
from odoo.exceptions import UserError
_logger = logging.getLogger(__name__)


MESES = {
    1: 'ENERO',
    2: 'FEBRERO',
    3: 'MARZO',
    4: 'ABRIL',
    5: 'MAYO',
    6: 'JUNIO',
    7: 'JULIO',
    8: 'AGOSTO',
    9: 'SEPTIEMBRE',
    10: 'OCTUBRE',
    11: 'NOVIEMBRE',
    12: 'DICIEMBRE',
}


class NominaHistoricaWizard(models.TransientModel):
    _name = "nomina.historica.wizard"

    archivo = fields.Binary(string='Archivo (*.xls)')
    archivo_filename = fields.Char(string='Nombre del archivo')

    def cargar_nomina_historica(self):
        if self.archivo_filename.split('.')[-1] not in ['xls', 'xlsx']:
            raise UserError('El archivo debe ser de tipo excel')
        decoded_data = base64.decodebytes(self.archivo)
        wb = xlrd.open_workbook(file_contents=decoded_data)
        worksheet = wb.sheet_by_index(0)

        if worksheet.nrows:
            fecha_inicio = worksheet.cell(1, 2).value
            if not fecha_inicio:
                raise UserError('El campo "Fecha Inicio" es obligatorio en la línea número 1 del excel.')
            fecha_inicio = xlrd.xldate_as_datetime(fecha_inicio, wb.datemode).date()

            fecha_fin = worksheet.cell(1, 3).value
            if not fecha_fin:
                raise UserError('El campo "Fecha Final" es obligatorio en la línea número 1 del excel.')
            fecha_fin = xlrd.xldate_as_datetime(fecha_fin, wb.datemode).date()

            payslip_run_id = self.env['hr.payslip.run'].create({
                'name': 'PLANILLA DE PAGO {0} {1}'.format(MESES[fecha_fin.month], fecha_fin.year),
                'date_start': fecha_inicio,
                'date_end': fecha_fin,
            })

        reglas_salariales = {}
        for fila in range(0, worksheet.nrows):
            if fila == 0:
                for regla in range(4, worksheet.ncols):
                    regla_cod = worksheet.cell(fila, regla).value
                    if regla_cod:
                        salary_rule_id = self.env['hr.salary.rule'].search([
                            ('code', '=', regla_cod)
                        ])
                        if not salary_rule_id:
                            raise UserError('No se encontró una regla salarial con el código: {0}, este error proviene de la línea número {1}, columna {2} del excel.'.format(regla_cod, fila + 1, regla + 1))
                        if len(salary_rule_id) > 1:
                            raise UserError('Se encontró más de una regla salarial con el código: {0} en el sistema.'.format(regla_cod))
                        reglas_salariales[regla] = salary_rule_id
                    else:
                        raise UserError('El código de la Regla Salarial es obligatorio en la línea número {0}, columna {1} del excel.'.format(fila + 1, regla + 1))
            else:
                _logger.warning("📄 PROCESANDO FILA EXCEL #%s", fila + 1)
                line = []
                dni = worksheet.cell(fila, 0).value
                if type(dni) == float:
                    dni = str(int(dni))
                if not dni:
                    raise UserError('El campo "DNI" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
                employee_id = self.env['hr.employee'].search([
                    ('identification_id', '=', dni)
                ])
                _logger.warning(
                    "👤 FILA #%s | Empleado: %s | DNI: %s",
                    fila + 1,
                    employee_id.name if employee_id else 'NO ENCONTRADO',
                    dni
                )
                if not employee_id:
                    raise UserError('No se encontró un empleado con el Nº identificación: {0}, este error proviene de la línea número {1} del excel.'.format(dni, fila + 1))

                fecha_inicio = worksheet.cell(fila, 2).value
                if not fecha_inicio:
                    raise UserError('El campo "Fecha Inicio" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
                fecha_inicio = xlrd.xldate_as_datetime(fecha_inicio, wb.datemode).date()

                fecha_fin = worksheet.cell(fila, 3).value
                if not fecha_fin:
                    raise UserError('El campo "Fecha Final" es obligatorio en la línea número {0} del excel.'.format(fila + 1))
                fecha_fin = xlrd.xldate_as_datetime(fecha_fin, wb.datemode).date()

                contract_id = self.env['hr.contract'].search([
                    '&',
                    ('employee_id', '=', employee_id.id),
                    '|', '|', '|', '|',
                    '&', '&',
                    ('date_start', '>=', fecha_inicio),
                    ('date_start', '<=', fecha_fin),
                    ('date_end', '>=', fecha_fin),
                    '&', '&',
                    ('date_start', '<=', fecha_inicio),
                    ('date_end', '>=', fecha_inicio),
                    ('date_end', '<=', fecha_fin),
                    '&', '&', '&',
                    ('date_start', '>=', fecha_inicio),
                    ('date_start', '<=', fecha_fin),
                    ('date_end', '>=', fecha_inicio),
                    ('date_end', '<=', fecha_fin),
                    '&',
                    ('date_start', '<=', fecha_inicio),
                    ('date_end', '>=', fecha_fin),
                    '&',
                    ('date_start', '<=', fecha_fin),
                    ('date_end', '=', False),
                ], limit=1)

                if not contract_id:
                    raise UserError(
                        'No se encontró un contrato para el empleado con Nº identificación: {0}, para el período de fecha mencionado.\n'
                        'Este error proviene de la línea número {1} del excel.'.format(dni, fila + 1))

                slip_data = self.env['hr.payslip'].onchange_employee_id(
                    fecha_inicio, fecha_fin, employee_id.id, contract_id.id
                )

                for regla in range(4, worksheet.ncols):
                    importe = worksheet.cell(fila, regla).value
                    if isinstance(importe, str):
                        importe = ' '.join(importe.split())
                    if importe:
                        line.append((0, 0, {
                            'name': reglas_salariales[regla].name,
                            'code': reglas_salariales[regla].code,
                            'category_id': reglas_salariales[regla].category_id.id,
                            'quantity': 1,
                            'rate': 100,
                            'salary_rule_id': reglas_salariales[regla].id,
                            'amount': importe,
                        }))

                dias_trabajados_valor = 0
                for regla in range(4, worksheet.ncols):
                    regla_obj = reglas_salariales.get(regla)
                    if regla_obj and regla_obj.code == 'JORDIAS':
                        dias_trabajados_valor = worksheet.cell(fila, regla).value
                        break  # ya lo encontramos

                # Si hay un valor válido, sustituimos/insertamos en worked_days_line_ids
                if dias_trabajados_valor:
                    worked_days = [{
                        'name': 'Días Trabajados',
                        'code': 'WORK100',
                        'number_of_days': dias_trabajados_valor,
                        'number_of_hours': dias_trabajados_valor * 8,  # puedes ajustar esto si son 6 o 7 horas por día
                        'contract_id': contract_id.id,
                    }]
                    print('dias trabajas',dias_trabajados_valor,employee_id.name)

                payslip_id = self.env['hr.payslip'].sudo().create({
                    'employee_id': employee_id.id,
                    'date_from': fecha_inicio,
                    'date_to': fecha_fin,
                    'contract_id': employee_id.contract_id.id,
                    'struct_id': employee_id.contract_id.struct_id.id,
                    'line_ids': line,
                    'input_line_ids': [(0, 0, x) for x in slip_data['value'].get('input_line_ids')],
                    'worked_days_line_ids': [(0, 0, x) for x in worked_days],
                    'payslip_run_id': payslip_run_id.id,
                    'name': payslip_run_id.name,
                })
                _logger.error(
                    "🧾 PAYSLIP CREADO | FILA EXCEL #%s | Empleado: %s | Payslip ID: %s",
                    fila + 1,
                    employee_id.name,
                    payslip_id.id
                )
                historico_lines = self.get_lineas_historico(payslip_id)
                payslip_id.get_sumas_provisiones(historico_lines)
                payslip_id.write({'historico_ids': historico_lines,'dias_trabajados': dias_trabajados_valor,'dias_enteros_trabajados': dias_trabajados_valor,})

    def get_lineas_historico(self, payslip_nuevo_id):
        resultado = {}
        resultado_final = []

        rule_ids = self.env['hr.salary.rule'].search([
            ('historico', '=', True)
        ])
        _logger.info(f"Reglas históricas encontradas: {[rule.code for rule in rule_ids]}")

        for rule_id in rule_ids:
            _logger.info(f"Procesando regla: {rule_id.code}")
            for x in range(5, 0, -1):
                historico_payslip_id = self.env['hr.payslip'].search([
                    ('date_from', '=', payslip_nuevo_id.date_from - relativedelta(months=x)),
                    ('employee_id', '=', payslip_nuevo_id.employee_id.id)
                ])
                if historico_payslip_id:
                    line_id = historico_payslip_id.line_ids.filtered(lambda y: y.salary_rule_id == rule_id)
                    if line_id:
                        line_id = line_id[0]
                        if rule_id.id in resultado:
                            resultado[rule_id.id]['data'].append(line_id.total)
                        else:
                            resultado[rule_id.id] = {
                                'name': rule_id.name,
                                'code': rule_id.code,
                                'data': [line_id.total],
                            }
                        _logger.debug(f"Mes -{x}: Regla {rule_id.code}, Total {line_id.total}")
                    else:
                        if rule_id.id in resultado:
                            resultado[rule_id.id]['data'].append(0.00)
                        else:
                            resultado[rule_id.id] = {
                                'name': rule_id.name,
                                'code': rule_id.code,
                                'data': [0.00],
                            }
                        _logger.debug(f"Mes -{x}: Regla {rule_id.code}, sin datos históricos")
                else:
                    if rule_id.id in resultado:
                        resultado[rule_id.id]['data'].append(0.00)
                    else:
                        resultado[rule_id.id] = {
                            'name': rule_id.name,
                            'code': rule_id.code,
                            'data': [0.00],
                        }
                    _logger.warning(f"No se encontró boleta histórica para Mes -{x}, regla: {rule_id.code}")

            mes_presente = payslip_nuevo_id.line_ids.filtered(lambda z: z.salary_rule_id == rule_id)
            if mes_presente:
                resultado[rule_id.id]['data'].append(mes_presente.total)
            else:
                resultado[rule_id.id]['data'].append(0.00)

            existio_historico = 0
            tot_historico = 0
            prom_historico = 0
            for element in resultado[rule_id.id]['data']:
                if element:
                    existio_historico += 1
                    tot_historico += element

            fecha_ajustada = payslip_nuevo_id.date_to + relativedelta(days=34)
            diferencia = relativedelta(fecha_ajustada, payslip_nuevo_id.employee_id.contract_id.first_contract_date)
            meses_trabajados = diferencia.years * 12 + diferencia.months
            _logger.info(f"Empleado {payslip_nuevo_id.employee_id.name}: Meses trabajados {meses_trabajados}")

            if meses_trabajados < 6 and rule_id.code in ['HE001', 'BONOTOT']:
                if existio_historico > 0:
                    prom_historico = tot_historico / meses_trabajados
                    _logger.info(
                        f"Regla {rule_id.code}: Promedio ajustado a {existio_historico} meses con datos: {prom_historico}")
                else:
                    prom_historico = 0
                    _logger.warning(f"Regla {rule_id.code}: No hay meses con datos para calcular promedio ajustado")
            else:
                if existio_historico >= 3:
                    prom_historico = self.my_round((tot_historico / 6),3)
                    _logger.info(f"Regla {rule_id.code}: Promedio estándar (6 meses): {prom_historico}")
                else:
                    _logger.warning(f"Regla {rule_id.code}: No hay suficientes datos para calcular promedio estándar")

            resultado[rule_id.id]['data'].append(tot_historico)
            resultado[rule_id.id]['data'].append(prom_historico)

        for record in resultado:
            _logger.info(
                f"Finalizando regla {record}: Total {resultado[record]['data'][6]}, Promedio {resultado[record]['data'][7]}")
            resultado_final.append((0, 0, {
                'name': resultado[record]['name'],
                'code': resultado[record]['code'],
                'mes5_anterior': resultado[record]['data'][0],
                'mes4_anterior': resultado[record]['data'][1],
                'mes3_anterior': resultado[record]['data'][2],
                'mes2_anterior': resultado[record]['data'][3],
                'mes1_anterior': resultado[record]['data'][4],
                'mes_presente': resultado[record]['data'][5],
                'total': resultado[record]['data'][6],
                'promedio': resultado[record]['data'][7],
                'salary_rule_id': record,
            }))

        return resultado_final

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)
