# -*- coding: utf-8 -*-

import math
import dateutil.parser

from num2words import num2words
from dateutil.relativedelta import relativedelta

from odoo import api, models, fields
from odoo.exceptions import UserError
import logging
_logger = logging.getLogger(__name__)


MOTIVO_SALIDA = {
    'fired': 'DESPIDO',
    'resigned': 'RENUNCIA VOLUNTARIA',
    'retired': 'TÉRMINO DE CONTRATO',
    'finish_test': 'TÉRMINO DE PERIODO PRUEBA',
    'fired_mutuo': 'MUTUO DISENSO',
    'finish_contract': 'FIN DE CONTRATO',
}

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


class LiquidacionWizard(models.TransientModel):
    _name = "liquidacion.wizard"

    monto_art_57 = fields.Monetary(
        string="Monto Art. 57°",
        related='employee_id.monto_art_57',
        currency_field='currency_id'
    )

    renta_5ta_art_57 = fields.Monetary(
        string="Renta 5ta Art. 57°",
        related='employee_id.renta_5ta_art_57',
        currency_field='currency_id'
    )

    anio = fields.Integer(string='Años')
    mes = fields.Integer(string='Meses')
    dia = fields.Integer(string='Dias')

    def _get_dif_auto(self, fch_inicio, fch_fin):
        return relativedelta(fch_fin, fch_inicio)

    def _get_dif_manual(self, fch_inicio=None, fch_fin=None):
        return relativedelta(
            years=self.anio or 0,
            months=self.mes or 0,
            days=self.dia or 0
        )


    def get_bono_prom(self, planilla_id):
        return sum(planilla_id.historico_ids.filtered(lambda x: x.salary_rule_id.tipo == 'bono').mapped('promedio'))

    @api.depends('employee_id')
    def _compute_ultimo_contrato(self):
        payslip_obj = self.env['hr.payslip']
        for record in self:
            fch_ingreso = False
            fch_cese = False
            tiempo_servicio = ''
            departure_reason = False
            currency_id = self.env.ref('base.PEN', False)
            sueldo_basico = 0
            asignacion_familiar = 0
            hora_extra_prom = 0
            bono_prom = 0
            grat_prom = 0
            sub_total = 0
            total = 0
            cts_abonada = False
            cts_por_abonar = False
            cts_por_abonar_meses = False
            cts_por_abonar_meses_formula = False
            cts_por_abonar_meses_monto = 0
            cts_por_abonar_dias = False
            cts_por_abonar_dias_formula = False
            cts_por_abonar_dias_monto = 0
            cts_descuento_dias = 0
            cts_descuento_dias_texto = False
            cts_descuento_formula = False
            cts_descuento_monto = 0
            cts_por_abonar_total_monto = 0
            gratificacion_por_abonar = False
            gratificacion_por_abonar_meses = False
            gratificacion_por_abonar_meses_formula = False
            gratificacion_por_abonar_meses_monto = 0
            gratificacion_por_abonar_dias = False
            gratificacion_por_abonar_dias_formula = False
            gratificacion_por_abonar_dias_monto = 0
            gratificacion_descuento_dias = 0
            gratificacion_descuento_dias_texto = False
            gratificacion_descuento_formula = False
            gratificacion_descuento_monto = 0
            gratificacion_por_abonar_total_monto = 0
            gratificacion_por_abonar_bonificacion = 0
            vacaciones_anteriores = False
            vacaciones_por_abonar = False
            vacaciones_por_abonar_anos = False
            vacaciones_por_abonar_anos_formula = False
            vacaciones_por_abonar_anos_monto = 0
            vacaciones_por_abonar_meses = False
            vacaciones_por_abonar_meses_formula = False
            vacaciones_por_abonar_meses_monto = 0
            vacaciones_por_abonar_dias = False
            vacaciones_por_abonar_dias_formula = False
            vacaciones_por_abonar_dias_monto = 0
            vacaciones_por_abonar_subtotal_monto = 0
            vacaciones_por_abonar_afp_monto = 0
            vacaciones_por_abonar_total_monto = 0
            rem_computable = 0
            liquidacion_total = 0
            nombre_afp = ''
            nombre_empresa = ''
            tipo_doc = ''
            fecha_cese_texto = ''
            if record.employee_id:
                nombre_empresa = record.employee_id.company_id.name
                tipo_doc = record.employee_id.identification_type_id.name
                contract_id = record.env['hr.contract'].search([
                    ('employee_id', '=', record.employee_id.id),
                ], order='date_start desc', limit=1)
                if contract_id:

                    # 🔴 VALIDACION PRACTICANTE
                    is_practicante = record.employee_id.categoria_kmc == 'practicante'
                    _logger.info("Empleado %s | categoria_kmc=%s | practicante=%s",
                                 record.employee_id.name,
                                 record.employee_id.categoria_kmc,
                                 is_practicante)
                    # 🚨 SI ES PRACTICANTE → NO CALCULAR NADA
                    if is_practicante:
                        _logger.warning("⚠️ Empleado practicante → LBS en 0")

                        # Datos básicos
                        fch_ingreso = contract_id.first_contract_date
                        fch_cese = contract_id.date_end
                        currency_id = contract_id.currency_id

                        nombre_empresa = record.employee_id.company_id.name or ''
                        tipo_doc = record.employee_id.identification_type_id.name or ''
                        nombre_afp = ''
                        fecha_cese_texto = ''
                        departure_reason = ''
                        tiempo_servicio = ''
                        rem_computable = 0

                        # Valores monetarios
                        sueldo_basico = 0
                        asignacion_familiar = 0
                        hora_extra_prom = 0
                        bono_prom = 0
                        sub_total = 0
                        grat_prom = 0
                        total = 0

                        # CTS
                        cts_abonada = ''
                        cts_por_abonar = ''
                        cts_por_abonar_meses = ''
                        cts_por_abonar_meses_formula = ''
                        cts_por_abonar_meses_monto = 0
                        cts_por_abonar_dias = ''
                        cts_por_abonar_dias_formula = ''
                        cts_por_abonar_dias_monto = 0
                        cts_descuento_dias = 0
                        cts_descuento_dias_texto = ''
                        cts_descuento_formula = ''
                        cts_descuento_monto = 0
                        cts_por_abonar_total_monto = 0

                        # GRATIFICACION
                        gratificacion_por_abonar = ''
                        gratificacion_por_abonar_meses = ''
                        gratificacion_por_abonar_meses_formula = ''
                        gratificacion_por_abonar_meses_monto = 0
                        gratificacion_por_abonar_dias = ''
                        gratificacion_por_abonar_dias_formula = ''
                        gratificacion_por_abonar_dias_monto = 0
                        gratificacion_descuento_dias = 0
                        gratificacion_descuento_dias_texto = ''
                        gratificacion_descuento_formula = ''
                        gratificacion_descuento_monto = 0
                        gratificacion_por_abonar_bonificacion = 0
                        gratificacion_por_abonar_total_monto = 0

                        # VACACIONES
                        vacaciones_anteriores = []
                        vacaciones_por_abonar = ''
                        vacaciones_por_abonar_anos = ''
                        vacaciones_por_abonar_anos_formula = ''
                        vacaciones_por_abonar_anos_monto = 0
                        vacaciones_por_abonar_meses = ''
                        vacaciones_por_abonar_meses_formula = ''
                        vacaciones_por_abonar_meses_monto = 0
                        vacaciones_por_abonar_dias = ''
                        vacaciones_por_abonar_dias_formula = ''
                        vacaciones_por_abonar_dias_monto = 0
                        vacaciones_por_abonar_subtotal_monto = 0
                        vacaciones_por_abonar_afp_monto = 0
                        vacaciones_por_abonar_total_monto = 0

                        liquidacion_total = 0

                        # 🔴 ASIGNAR TODOS LOS FIELDS (esto evita el error)
                        record.fch_ingreso = fch_ingreso
                        record.fch_cese = fch_cese
                        record.tiempo_servicio = tiempo_servicio
                        record.departure_reason = departure_reason
                        record.currency_id = currency_id

                        record.sueldo_basico = 0
                        record.asignacion_familiar = 0
                        record.hora_extra_prom = 0
                        record.bono_prom = 0
                        record.sub_total = 0
                        record.grat_prom = 0
                        record.total = 0

                        record.cts_abonada = cts_abonada
                        record.cts_por_abonar = cts_por_abonar
                        record.cts_por_abonar_meses = cts_por_abonar_meses
                        record.cts_por_abonar_meses_formula = cts_por_abonar_meses_formula
                        record.cts_por_abonar_meses_monto = 0
                        record.cts_por_abonar_dias = cts_por_abonar_dias
                        record.cts_por_abonar_dias_formula = cts_por_abonar_dias_formula
                        record.cts_por_abonar_dias_monto = 0
                        record.cts_descuento_dias = 0
                        record.cts_descuento_dias_texto = cts_descuento_dias_texto
                        record.cts_descuento_formula = cts_descuento_formula
                        record.cts_descuento_monto = 0
                        record.cts_por_abonar_total_monto = 0

                        record.gratificacion_por_abonar = gratificacion_por_abonar
                        record.gratificacion_por_abonar_meses = gratificacion_por_abonar_meses
                        record.gratificacion_por_abonar_meses_formula = gratificacion_por_abonar_meses_formula
                        record.gratificacion_por_abonar_meses_monto = 0
                        record.gratificacion_por_abonar_dias = gratificacion_por_abonar_dias
                        record.gratificacion_por_abonar_dias_formula = gratificacion_por_abonar_dias_formula
                        record.gratificacion_por_abonar_dias_monto = 0
                        record.gratificacion_descuento_dias = 0
                        record.gratificacion_descuento_dias_texto = gratificacion_descuento_dias_texto
                        record.gratificacion_descuento_formula = gratificacion_descuento_formula
                        record.gratificacion_descuento_monto = 0
                        record.gratificacion_por_abonar_bonificacion = 0
                        record.gratificacion_por_abonar_total_monto = 0

                        record.vacaciones_anteriores = '[]'
                        record.vacaciones_por_abonar = vacaciones_por_abonar
                        record.vacaciones_por_abonar_anos = vacaciones_por_abonar_anos
                        record.vacaciones_por_abonar_anos_formula = vacaciones_por_abonar_anos_formula
                        record.vacaciones_por_abonar_anos_monto = 0
                        record.vacaciones_por_abonar_meses = vacaciones_por_abonar_meses
                        record.vacaciones_por_abonar_meses_formula = vacaciones_por_abonar_meses_formula
                        record.vacaciones_por_abonar_meses_monto = 0
                        record.vacaciones_por_abonar_dias = vacaciones_por_abonar_dias
                        record.vacaciones_por_abonar_dias_formula = vacaciones_por_abonar_dias_formula
                        record.vacaciones_por_abonar_dias_monto = 0
                        record.vacaciones_por_abonar_subtotal_monto = 0
                        record.vacaciones_por_abonar_afp_monto = 0
                        record.vacaciones_por_abonar_total_monto = 0

                        record.liquidacion_total = 0
                        record.liquidacion_total_texto = 'NO APLICA BENEFICIOS SOCIALES'

                        record.rem_computable = 0
                        record.nombre_afp = ''
                        record.nombre_empresa = nombre_empresa
                        record.tipo_doc = tipo_doc
                        record.fecha_cese_texto = ''

                        continue


                    departure_reason = MOTIVO_SALIDA[record.employee_id.departure_reason] if record.employee_id.departure_reason else False
                    currency_id = contract_id.currency_id

                    fch_ingreso = contract_id.first_contract_date
                    fch_cese = contract_id.date_end
                    fecha_cese_texto = '{0}, {1} DE {2} DEL {3}'.format(
                        record.employee_id.company_id.partner_id.l10n_pe_district.name.upper(),
                        fch_cese.day,
                        MESES[fch_cese.month],
                        fch_cese.year,
                    )

                    # 🔴 VALIDACIÓN: SI TRABAJÓ ≤ 29 DÍAS → TODO EN 0
                    dias_trabajados = (fch_cese - fch_ingreso).days + 1

                    _logger.warning(
                        "🧪 VALIDACIÓN LBS (WIZARD) | Empleado: %s | Ingreso: %s | Cese: %s | Días: %s",
                        record.employee_id.name, fch_ingreso, fch_cese, dias_trabajados
                    )

                    if dias_trabajados <= 29:
                        _logger.warning("⛔ LBS = 0 en wizard → trabajó %s días (<=29)", dias_trabajados)

                        # Datos básicos
                        fch_ingreso = contract_id.first_contract_date
                        fch_cese = contract_id.date_end
                        currency_id = contract_id.currency_id

                        nombre_empresa = record.employee_id.company_id.name or ''
                        tipo_doc = record.employee_id.identification_type_id.name or ''
                        nombre_afp = ''
                        fecha_cese_texto = ''
                        departure_reason = ''
                        tiempo_servicio = ''
                        rem_computable = 0

                        # Valores monetarios
                        sueldo_basico = 0
                        asignacion_familiar = 0
                        hora_extra_prom = 0
                        bono_prom = 0
                        sub_total = 0
                        grat_prom = 0
                        total = 0

                        # CTS
                        cts_abonada = ''
                        cts_por_abonar = ''
                        cts_por_abonar_meses = ''
                        cts_por_abonar_meses_formula = ''
                        cts_por_abonar_meses_monto = 0
                        cts_por_abonar_dias = ''
                        cts_por_abonar_dias_formula = ''
                        cts_por_abonar_dias_monto = 0
                        cts_descuento_dias = 0
                        cts_descuento_dias_texto = ''
                        cts_descuento_formula = ''
                        cts_descuento_monto = 0
                        cts_por_abonar_total_monto = 0

                        # GRATIFICACION
                        gratificacion_por_abonar = ''
                        gratificacion_por_abonar_meses = ''
                        gratificacion_por_abonar_meses_formula = ''
                        gratificacion_por_abonar_meses_monto = 0
                        gratificacion_por_abonar_dias = ''
                        gratificacion_por_abonar_dias_formula = ''
                        gratificacion_por_abonar_dias_monto = 0
                        gratificacion_descuento_dias = 0
                        gratificacion_descuento_dias_texto = ''
                        gratificacion_descuento_formula = ''
                        gratificacion_descuento_monto = 0
                        gratificacion_por_abonar_bonificacion = 0
                        gratificacion_por_abonar_total_monto = 0

                        # VACACIONES
                        vacaciones_anteriores = []
                        vacaciones_por_abonar = ''
                        vacaciones_por_abonar_anos = ''
                        vacaciones_por_abonar_anos_formula = ''
                        vacaciones_por_abonar_anos_monto = 0
                        vacaciones_por_abonar_meses = ''
                        vacaciones_por_abonar_meses_formula = ''
                        vacaciones_por_abonar_meses_monto = 0
                        vacaciones_por_abonar_dias = ''
                        vacaciones_por_abonar_dias_formula = ''
                        vacaciones_por_abonar_dias_monto = 0
                        vacaciones_por_abonar_subtotal_monto = 0
                        vacaciones_por_abonar_afp_monto = 0
                        vacaciones_por_abonar_total_monto = 0

                        liquidacion_total = 0

                        # 🔴 ASIGNAR TODOS LOS FIELDS (esto evita el error)
                        record.fch_ingreso = fch_ingreso
                        record.fch_cese = fch_cese
                        record.tiempo_servicio = tiempo_servicio
                        record.departure_reason = departure_reason
                        record.currency_id = currency_id

                        record.sueldo_basico = 0
                        record.asignacion_familiar = 0
                        record.hora_extra_prom = 0
                        record.bono_prom = 0
                        record.sub_total = 0
                        record.grat_prom = 0
                        record.total = 0

                        record.cts_abonada = cts_abonada
                        record.cts_por_abonar = cts_por_abonar
                        record.cts_por_abonar_meses = cts_por_abonar_meses
                        record.cts_por_abonar_meses_formula = cts_por_abonar_meses_formula
                        record.cts_por_abonar_meses_monto = 0
                        record.cts_por_abonar_dias = cts_por_abonar_dias
                        record.cts_por_abonar_dias_formula = cts_por_abonar_dias_formula
                        record.cts_por_abonar_dias_monto = 0
                        record.cts_descuento_dias = 0
                        record.cts_descuento_dias_texto = cts_descuento_dias_texto
                        record.cts_descuento_formula = cts_descuento_formula
                        record.cts_descuento_monto = 0
                        record.cts_por_abonar_total_monto = 0

                        record.gratificacion_por_abonar = gratificacion_por_abonar
                        record.gratificacion_por_abonar_meses = gratificacion_por_abonar_meses
                        record.gratificacion_por_abonar_meses_formula = gratificacion_por_abonar_meses_formula
                        record.gratificacion_por_abonar_meses_monto = 0
                        record.gratificacion_por_abonar_dias = gratificacion_por_abonar_dias
                        record.gratificacion_por_abonar_dias_formula = gratificacion_por_abonar_dias_formula
                        record.gratificacion_por_abonar_dias_monto = 0
                        record.gratificacion_descuento_dias = 0
                        record.gratificacion_descuento_dias_texto = gratificacion_descuento_dias_texto
                        record.gratificacion_descuento_formula = gratificacion_descuento_formula
                        record.gratificacion_descuento_monto = 0
                        record.gratificacion_por_abonar_bonificacion = 0
                        record.gratificacion_por_abonar_total_monto = 0

                        record.vacaciones_anteriores = '[]'
                        record.vacaciones_por_abonar = vacaciones_por_abonar
                        record.vacaciones_por_abonar_anos = vacaciones_por_abonar_anos
                        record.vacaciones_por_abonar_anos_formula = vacaciones_por_abonar_anos_formula
                        record.vacaciones_por_abonar_anos_monto = 0
                        record.vacaciones_por_abonar_meses = vacaciones_por_abonar_meses
                        record.vacaciones_por_abonar_meses_formula = vacaciones_por_abonar_meses_formula
                        record.vacaciones_por_abonar_meses_monto = 0
                        record.vacaciones_por_abonar_dias = vacaciones_por_abonar_dias
                        record.vacaciones_por_abonar_dias_formula = vacaciones_por_abonar_dias_formula
                        record.vacaciones_por_abonar_dias_monto = 0
                        record.vacaciones_por_abonar_subtotal_monto = 0
                        record.vacaciones_por_abonar_afp_monto = 0
                        record.vacaciones_por_abonar_total_monto = 0

                        record.liquidacion_total = 0
                        record.liquidacion_total_texto = 'NO APLICA BENEFICIOS SOCIALES'

                        record.rem_computable = 0
                        record.nombre_afp = ''
                        record.nombre_empresa = nombre_empresa
                        record.tipo_doc = tipo_doc
                        record.fecha_cese_texto = ''

                        continue

                    # Ajustar la fecha de cese solo si se cumple la lógica específica
                    dias_en_mes_ingreso = (
                                fch_ingreso + relativedelta(day=31)).day  # Total de días en el mes de ingreso
                    dias_trabajados_mes_ingreso = dias_en_mes_ingreso - fch_ingreso.day + 1

                    if dias_en_mes_ingreso == 31 and dias_trabajados_mes_ingreso <= 10:
                        fch_cese_ajustada = fch_cese + relativedelta(days=1)
                        _logger.info("Fecha de cese ajustada: %s (se sumó 1 día)", fch_cese_ajustada)
                    else:
                        fch_cese_ajustada = fch_cese
                        _logger.info("Fecha de cese sin ajuste: %s", fch_cese_ajustada)

                    # Calcular tiempo de servicio con la fecha ajustada
                    tiempo_servicio = payslip_obj.lbs_get_tiempo_servicio(fch_cese_ajustada, fch_ingreso)

                    if record.anio or record.mes or record.dia:

                        anios = record.anio or 0
                        meses = record.mes or 0
                        dias = record.dia or 0
                        partes = []
                        if anios > 0:
                            partes.append(f"{anios} año{'s' if anios != 1 else ''}")
                        if meses > 0:
                            partes.append(f"{meses} mes{'es' if meses != 1 else ''}")
                        if dias > 0:
                            partes.append(f"{dias} día{'s' if dias != 1 else ''}")

                        tiempo_servicio = " ".join(partes)
                        _logger.info( "Tiempo de servicio manual → %s", tiempo_servicio )
                    else:
                        tiempo_servicio = payslip_obj.lbs_get_tiempo_servicio(
                            fch_cese_ajustada,
                            fch_ingreso
                        )

                        _logger.info(
                            "Tiempo de servicio calculado automáticamente → %s",
                            tiempo_servicio
                        )



                    sueldo_basico = payslip_obj.lbs_get_sueldo_basico(contract_id)
                    asignacion_familiar = payslip_obj.lbs_get_asignacion_familiar(record.employee_id)
                    hora_extra_prom, bono_prom = payslip_obj.lbs_get_prom(record.employee_id)
                    sub_total = payslip_obj.lbs_get_sub_total(sueldo_basico, asignacion_familiar, hora_extra_prom, bono_prom)
                    grat_prom = payslip_obj.lbs_get_grat_prom(record.employee_id, sub_total, sueldo_basico)
                    print(grat_prom,'promedio grati')
                    total = payslip_obj.lbs_get_total(sub_total, grat_prom)

                    # CTS
                    fch_por_abonar, cts_abonada, cts_por_abonar = payslip_obj.lbs_cts(fch_ingreso, fch_cese)
                    dif = record._get_dif_auto(
                        fch_por_abonar,
                        fch_cese + relativedelta(days=1)
                    )
                    cts_por_abonar_meses, cts_por_abonar_meses_formula = payslip_obj.lbs_cts_meses_texto(total, dif.months)
                    cts_por_abonar_meses_monto = payslip_obj.lbs_cts_meses_monto(total, dif.months)
                    cts_por_abonar_dias, cts_por_abonar_dias_formula = payslip_obj.lbs_cts_dias_texto(total, dif.days)
                    cts_por_abonar_dias_monto = payslip_obj.lbs_cts_dias_monto(total, dif.days)
                    cts_descuento_dias, cts_descuento_dias_texto, cts_descuento_formula = payslip_obj.lbs_cts_descuento_texto(total, record.employee_id, fch_cese)
                    cts_descuento_monto = payslip_obj.lbs_cts_descuento_monto(total, cts_descuento_dias)
                    cts_por_abonar_total_monto = payslip_obj.lbs_cts_total(cts_por_abonar_meses_monto, cts_por_abonar_dias_monto, cts_descuento_monto)

                    # Gratificaciones truncas
                    # Gratificaciones truncas
                    _logger.info("━━━━━━━━━━━━━━━━ GRATIFICACIÓN TRUNCA ━━━━━━━━━━━━━━━━")
                    _logger.info("Empleado: %s", record.employee_id.name)
                    _logger.info("Fecha ingreso: %s | Fecha cese: %s", fch_ingreso, fch_cese)

                    fch_por_abonar, gratificacion_por_abonar = payslip_obj.lbs_grat_truca(
                        fch_cese, fch_ingreso, record.employee_id
                    )

                    _logger.info("📅 Fecha por abonar: %s", fch_por_abonar)
                    _logger.info("💰 Base gratificación por abonar: %s", gratificacion_por_abonar)

                    dif = record._get_dif_auto(
                        fch_por_abonar,
                        fch_cese + relativedelta(days=1)
                    )

                    _logger.info("⏳ Diferencia calculada -> Meses: %s | Días: %s", dif.months, dif.days)

                    # Meses
                    gratificacion_por_abonar_meses, gratificacion_por_abonar_meses_formula = payslip_obj.lbs_grat_truca_meses_texto(
                        sub_total, dif.months
                    )
                    gratificacion_por_abonar_meses_monto = payslip_obj.lbs_grat_truca_meses_monto(
                        sub_total, dif.months
                    )

                    _logger.info("📆 Meses -> Texto: %s", gratificacion_por_abonar_meses)
                    _logger.info("📆 Meses -> Fórmula: %s", gratificacion_por_abonar_meses_formula)
                    _logger.info("📆 Meses -> Monto: %s", gratificacion_por_abonar_meses_monto)

                    # Días
                    gratificacion_por_abonar_dias, gratificacion_por_abonar_dias_formula = payslip_obj.lbs_grat_truca_dias_texto(
                        sub_total, dif.days
                    )
                    gratificacion_por_abonar_dias_monto = payslip_obj.lbs_grat_truca_dias_monto(
                        sub_total, dif.days
                    )

                    _logger.info("📅 Días -> Texto: %s", gratificacion_por_abonar_dias)
                    _logger.info("📅 Días -> Fórmula: %s", gratificacion_por_abonar_dias_formula)
                    _logger.info("📅 Días -> Monto: %s", gratificacion_por_abonar_dias_monto)

                    # Descuentos
                    gratificacion_descuento_dias, gratificacion_descuento_dias_texto, gratificacion_descuento_formula = payslip_obj.lbs_grat_truca_descuento_texto(
                        sub_total, record.employee_id, fch_cese
                    )
                    gratificacion_descuento_monto = payslip_obj.lbs_grat_truca_descuento_monto(
                        sub_total, gratificacion_descuento_dias
                    )

                    _logger.info("➖ Descuento días: %s", gratificacion_descuento_dias)
                    _logger.info("➖ Descuento texto: %s", gratificacion_descuento_dias_texto)
                    _logger.info("➖ Descuento fórmula: %s", gratificacion_descuento_formula)
                    _logger.info("➖ Descuento monto: %s", gratificacion_descuento_monto)

                    # Subtotal
                    gratificacion_por_abonar_subtotal_monto = payslip_obj.lbs_grat_truca_subtotal(
                        gratificacion_por_abonar_meses_monto,
                        gratificacion_por_abonar_dias_monto,
                        gratificacion_descuento_monto
                    )

                    _logger.info("🧮 Subtotal gratificación: %s", gratificacion_por_abonar_subtotal_monto)

                    # Bonificación
                    gratificacion_por_abonar_bonificacion = payslip_obj.lbs_grat_truca_bonificacion(
                        record.employee_id,
                        gratificacion_por_abonar_subtotal_monto
                    )

                    _logger.info("🎁 Bonificación: %s", gratificacion_por_abonar_bonificacion)

                    # Total
                    gratificacion_por_abonar_total_monto = payslip_obj.lbs_grat_truca_total(
                        gratificacion_por_abonar_subtotal_monto,
                        gratificacion_por_abonar_bonificacion
                    )

                    _logger.info("💵 TOTAL GRATIFICACIÓN TRUNCA: %s", gratificacion_por_abonar_total_monto)
                    _logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

                    # Vacaciones truncas
                    fch_por_abonar, vacaciones_por_abonar = payslip_obj.lbs_vac_trunca(fch_ingreso, fch_cese)
                    dif = record._get_dif_manual(
                        fch_por_abonar,
                        fch_cese
                    )
                    print('fecha por abonar', fch_por_abonar)

                    # Validar días según lógica de tiempo de servicio
                    dias_en_mes_ingreso = (fch_ingreso + relativedelta(day=31)).day
                    dias_trabajados_mes_ingreso = dias_en_mes_ingreso - fch_ingreso.day + 1

                    _logger.info("Días en mes de ingreso: %s", dias_en_mes_ingreso)
                    _logger.info("Días trabajados mes de ingreso: %s", dias_trabajados_mes_ingreso)

                    if dias_en_mes_ingreso == 31 and dias_trabajados_mes_ingreso <= 10:
                        if record.anio or record.mes or record.dia:
                            # 🔥 SI ES MANUAL → NO aplicar lógica rara
                            dif_dias = dif.days
                        else:
                            dif_dias = dif.days + 1

                            # lógica original
                            if dias_en_mes_ingreso == 31 and dias_trabajados_mes_ingreso <= 10:
                                dif_dias = dif.days + 1

                            if fch_ingreso.month == 2 and fch_cese.month == 3:
                                es_bisiesto = (fch_ingreso.year % 4 == 0 and fch_ingreso.year % 100 != 0) or (
                                        fch_ingreso.year % 400 == 0)
                                if not es_bisiesto:
                                    dif_dias += 1
                        _logger.info("Días ajustados para vacaciones truncas: %s", dif_dias)
                    else:
                        if record.anio or record.mes or record.dia:
                            dif_dias = dif.days
                        else:
                            dif_dias = dif.days + 1

                            if dias_en_mes_ingreso == 31 and dias_trabajados_mes_ingreso <= 10:
                                dif_dias = dif.days + 1

                            if fch_ingreso.month == 2 and fch_cese.month == 3:
                                es_bisiesto = (fch_ingreso.year % 4 == 0 and fch_ingreso.year % 100 != 0) or (
                                        fch_ingreso.year % 400 == 0)
                                if not es_bisiesto:
                                    dif_dias += 1

                    if fch_ingreso.month == 2 and fch_cese.month == 3:
                        es_bisiesto = (fch_ingreso.year % 4 == 0 and fch_ingreso.year % 100 != 0) or (
                                    fch_ingreso.year % 400 == 0)
                        if not es_bisiesto:
                            dif_dias += 1  # Febrero con 28 días, sumamos 2
                        else:
                            dif_dias += 0  # Febrero con 29 días, sumamos 1
                        _logger.info("Ajuste de febrero aplicado. Días corregidos: %s", dif_dias)

                    vacaciones_anteriores = payslip_obj.lbs_vac_trunca_anteriores(record.employee_id, sub_total)
                    print('vacaciones anteriores', vacaciones_anteriores)
                    tot_vacaciones_anteriores = sum(vac['monto'] for vac in vacaciones_anteriores)

                    vacaciones_por_abonar_anos, vacaciones_por_abonar_anos_formula = payslip_obj.lbs_vac_trunca_ano_texto(
                        sub_total, dif.years)
                    vacaciones_por_abonar_anos_monto = payslip_obj.lbs_vac_trunca_ano_monto(sub_total, dif.years)

                    vacaciones_por_abonar_meses, vacaciones_por_abonar_meses_formula = payslip_obj.lbs_vac_trunca_mes_texto(
                        sub_total, dif.months)
                    vacaciones_por_abonar_meses_monto = payslip_obj.lbs_vac_trunca_mes_monto(sub_total, dif.months)

                    vacaciones_por_abonar_dias, vacaciones_por_abonar_dias_formula = payslip_obj.lbs_vac_trunca_dia_texto(
                        sub_total, dif_dias)
                    vacaciones_por_abonar_dias_monto = payslip_obj.lbs_vac_trunca_dia_monto(sub_total, dif_dias)

                    _logger.info("Vacaciones días calculados: %s", vacaciones_por_abonar_dias)

                    vacaciones_por_abonar_subtotal_monto = payslip_obj.lbs_vac_trunca_subtotal_monto(
                        vacaciones_por_abonar_anos_monto,
                        vacaciones_por_abonar_meses_monto,
                        vacaciones_por_abonar_dias_monto,
                        tot_vacaciones_anteriores
                    )

                    nombre_afp, porcentaje_afp = payslip_obj.lbs_vac_trunca_porcentaje_afp(record.employee_id)
                    _logger.info("Porcentaje AFP: %s", porcentaje_afp)

                    vacaciones_por_abonar_afp_monto = payslip_obj.lbs_vac_trunca_afp_monto(
                        vacaciones_por_abonar_subtotal_monto,
                        porcentaje_afp,
                        record.employee_id
                    )

                    _logger.info("Monto AFP vacaciones truncas: %s", vacaciones_por_abonar_afp_monto)

                    vacaciones_por_abonar_total_monto = payslip_obj.lbs_vac_trunca_total_monto(
                        vacaciones_por_abonar_subtotal_monto,
                        vacaciones_por_abonar_afp_monto,
                        record.employee_id
                    )
                    # # Vacaciones truncas
                    # fch_por_abonar, vacaciones_por_abonar = payslip_obj.lbs_vac_trunca(fch_ingreso, fch_cese)
                    # dif = relativedelta(fch_cese + relativedelta(days=0), fch_por_abonar)
                    # print('fecha por abonar', fch_por_abonar)
                    #
                    # # Validar días según lógica de tiempo de servicio
                    # dias_en_mes_ingreso = (fch_ingreso + relativedelta(day=31)).day
                    # dias_trabajados_mes_ingreso = dias_en_mes_ingreso - fch_ingreso.day + 1
                    #
                    # if dias_en_mes_ingreso == 31 and dias_trabajados_mes_ingreso <= 10:
                    #     dif_dias = dif.days + 1
                    #     _logger.info("Días ajustados para vacaciones truncas: %s", dif_dias)
                    # else:
                    #     dif_dias = dif.days
                    #
                    # vacaciones_anteriores = payslip_obj.lbs_vac_trunca_anteriores(record.employee_id, sub_total)
                    # print('vacaciones anteriores', vacaciones_anteriores)
                    # tot_vacaciones_anteriores = sum(vac['monto'] for vac in vacaciones_anteriores)
                    # vacaciones_por_abonar_anos, vacaciones_por_abonar_anos_formula = payslip_obj.lbs_vac_trunca_ano_texto(
                    #     sub_total, dif.years)
                    # vacaciones_por_abonar_anos_monto = payslip_obj.lbs_vac_trunca_ano_monto(sub_total, dif.years)
                    # vacaciones_por_abonar_meses, vacaciones_por_abonar_meses_formula = payslip_obj.lbs_vac_trunca_mes_texto(
                    #     sub_total, dif.months)
                    # vacaciones_por_abonar_meses_monto = payslip_obj.lbs_vac_trunca_mes_monto(sub_total, dif.months)
                    # vacaciones_por_abonar_dias, vacaciones_por_abonar_dias_formula = payslip_obj.lbs_vac_trunca_dia_texto(
                    #     sub_total, dif_dias)
                    # vacaciones_por_abonar_dias_monto = payslip_obj.lbs_vac_trunca_dia_monto(sub_total, dif_dias)
                    #
                    # _logger.info("Vacaciones días calculados: %s", vacaciones_por_abonar_dias)
                    # vacaciones_por_abonar_subtotal_monto = payslip_obj.lbs_vac_trunca_subtotal_monto(
                    #     vacaciones_por_abonar_anos_monto,
                    #     vacaciones_por_abonar_meses_monto,
                    #     vacaciones_por_abonar_dias_monto,
                    #     tot_vacaciones_anteriores
                    # )
                    #
                    # nombre_afp, porcentaje_afp = payslip_obj.lbs_vac_trunca_porcentaje_afp(record.employee_id)
                    # _logger.info("Porcentaje AFP: %s", porcentaje_afp)
                    # vacaciones_por_abonar_afp_monto = payslip_obj.lbs_vac_trunca_afp_monto(
                    #     vacaciones_por_abonar_subtotal_monto,
                    #     porcentaje_afp,
                    #     record.employee_id
                    # )
                    # _logger.info("Monto AFP vacaciones truncas: %s", vacaciones_por_abonar_afp_monto)
                    # vacaciones_por_abonar_total_monto = payslip_obj.lbs_vac_trunca_total_monto(
                    #     vacaciones_por_abonar_subtotal_monto,
                    #     vacaciones_por_abonar_afp_monto,
                    #     record.employee_id
                    # )

                    # # Vacaciones truncas
                    # fch_por_abonar, vacaciones_por_abonar = payslip_obj.lbs_vac_trunca(fch_ingreso, fch_cese)
                    # dif = relativedelta(fch_cese + relativedelta(days=1), fch_por_abonar)
                    # vacaciones_anteriores = payslip_obj.lbs_vac_trunca_anteriores(record.employee_id, sub_total)
                    # tot_vacaciones_anteriores = sum(vac['monto'] for vac in vacaciones_anteriores)
                    # vacaciones_por_abonar_anos, vacaciones_por_abonar_anos_formula = payslip_obj.lbs_vac_trunca_ano_texto(sub_total, dif.years)
                    # vacaciones_por_abonar_anos_monto = payslip_obj.lbs_vac_trunca_ano_monto(sub_total, dif.years)
                    # vacaciones_por_abonar_meses, vacaciones_por_abonar_meses_formula = payslip_obj.lbs_vac_trunca_mes_texto(sub_total, dif.months)
                    # vacaciones_por_abonar_meses_monto = payslip_obj.lbs_vac_trunca_mes_monto(sub_total, dif.months)
                    # vacaciones_por_abonar_dias, vacaciones_por_abonar_dias_formula = payslip_obj.lbs_vac_trunca_dia_texto(sub_total, dif.days)
                    # vacaciones_por_abonar_dias_monto = payslip_obj.lbs_vac_trunca_dia_monto(sub_total, dif.days)
                    # print(vacaciones_por_abonar_dias, 'vacaciones dias')
                    # vacaciones_por_abonar_subtotal_monto = payslip_obj.lbs_vac_trunca_subtotal_monto(vacaciones_por_abonar_anos_monto, vacaciones_por_abonar_meses_monto, vacaciones_por_abonar_dias_monto, tot_vacaciones_anteriores)
                    #
                    # nombre_afp, porcentaje_afp = payslip_obj.lbs_vac_trunca_porcentaje_afp(record.employee_id)
                    # print(porcentaje_afp, 'PORCENTAJE AFP')
                    # vacaciones_por_abonar_afp_monto = payslip_obj.lbs_vac_trunca_afp_monto(vacaciones_por_abonar_subtotal_monto, porcentaje_afp, record.employee_id)
                    # print(vacaciones_por_abonar_afp_monto, 'monto AFP')
                    # vacaciones_por_abonar_total_monto = payslip_obj.lbs_vac_trunca_total_monto(vacaciones_por_abonar_subtotal_monto, vacaciones_por_abonar_afp_monto, record.employee_id)

                    # TOTAL
                    if not is_practicante:
                        liquidacion_total = payslip_obj.lbs_liquidacion_total(
                            cts_por_abonar_total_monto,
                            gratificacion_por_abonar_total_monto,
                            vacaciones_por_abonar_total_monto
                        )
                    else:
                        liquidacion_total = 0
                    # # Llamar a calcular_articulo_57 SOLO si el total de LBS es mayor a 0
                    # if liquidacion_total > 0:
                    #     datos_art_57 = self.calcular_articulo_57(record.employee_id, liquidacion_total,
                    #                                              gratificacion_por_abonar_total_monto,
                    #                                              vacaciones_por_abonar_total_monto)
                    #
                    #     _logger.info("Datos de Art. 57° calculados: %s", datos_art_57)
                    #
                    #     # Asignamos cada valor a su campo respectivo
                    #     record.monto_art_57 = datos_art_57.get("monto_art_57", 0.0)
                    #     record.renta_5ta_para_art_57 = datos_art_57.get("renta_5ta_para_art_57", 0.0)
                    #     record.neto_art_57 = datos_art_57.get("neto_art_57", 0.0)
                    # else:
                    #     record.monto_art_57 = 0.0
                    #     record.renta_5ta_para_art_57 = 0.0
                    #     record.neto_art_57 = 0.0


            record.fch_ingreso = fch_ingreso
            record.fch_cese = fch_cese
            record.tiempo_servicio = tiempo_servicio
            record.departure_reason = departure_reason
            record.currency_id = currency_id
            record.sueldo_basico = sueldo_basico
            record.asignacion_familiar = asignacion_familiar
            record.hora_extra_prom = hora_extra_prom
            record.bono_prom = bono_prom
            record.sub_total = sub_total
            record.grat_prom = self.my_round(grat_prom, 2)
            record.total = total
            record.cts_abonada = cts_abonada
            record.cts_por_abonar = cts_por_abonar
            record.cts_por_abonar_meses = cts_por_abonar_meses
            record.cts_por_abonar_meses_formula = cts_por_abonar_meses_formula
            record.cts_por_abonar_meses_monto = cts_por_abonar_meses_monto
            record.cts_por_abonar_dias = cts_por_abonar_dias
            record.cts_por_abonar_dias_formula = cts_por_abonar_dias_formula
            record.cts_por_abonar_dias_monto = cts_por_abonar_dias_monto
            record.cts_descuento_dias = cts_descuento_dias
            record.cts_descuento_dias_texto = cts_descuento_dias_texto
            record.cts_descuento_formula = cts_descuento_formula
            record.cts_descuento_monto = cts_descuento_monto
            record.cts_por_abonar_total_monto = cts_por_abonar_total_monto
            record.gratificacion_por_abonar = gratificacion_por_abonar
            record.gratificacion_por_abonar_meses = gratificacion_por_abonar_meses
            record.gratificacion_por_abonar_meses_formula = gratificacion_por_abonar_meses_formula
            record.gratificacion_por_abonar_meses_monto = gratificacion_por_abonar_meses_monto
            record.gratificacion_por_abonar_dias = gratificacion_por_abonar_dias
            record.gratificacion_por_abonar_dias_formula = gratificacion_por_abonar_dias_formula
            record.gratificacion_por_abonar_dias_monto = gratificacion_por_abonar_dias_monto
            record.gratificacion_descuento_dias = gratificacion_descuento_dias
            record.gratificacion_descuento_dias_texto = gratificacion_descuento_dias_texto
            record.gratificacion_descuento_formula = gratificacion_descuento_formula
            record.gratificacion_descuento_monto = gratificacion_descuento_monto
            record.gratificacion_por_abonar_bonificacion = gratificacion_por_abonar_bonificacion
            record.gratificacion_por_abonar_total_monto = gratificacion_por_abonar_total_monto
            record.vacaciones_anteriores = str(vacaciones_anteriores)
            record.vacaciones_por_abonar = vacaciones_por_abonar
            record.vacaciones_por_abonar_anos = vacaciones_por_abonar_anos
            record.vacaciones_por_abonar_anos_formula = vacaciones_por_abonar_anos_formula
            record.vacaciones_por_abonar_anos_monto = vacaciones_por_abonar_anos_monto
            record.vacaciones_por_abonar_meses = vacaciones_por_abonar_meses
            record.vacaciones_por_abonar_meses_formula = vacaciones_por_abonar_meses_formula
            record.vacaciones_por_abonar_meses_monto = vacaciones_por_abonar_meses_monto
            record.vacaciones_por_abonar_dias = vacaciones_por_abonar_dias
            record.vacaciones_por_abonar_dias_formula = vacaciones_por_abonar_dias_formula
            record.vacaciones_por_abonar_dias_monto = vacaciones_por_abonar_dias_monto
            record.vacaciones_por_abonar_subtotal_monto = vacaciones_por_abonar_subtotal_monto
            record.vacaciones_por_abonar_afp_monto = vacaciones_por_abonar_afp_monto
            record.vacaciones_por_abonar_total_monto = vacaciones_por_abonar_total_monto
            record.liquidacion_total = liquidacion_total
            record.liquidacion_total_texto = 'SON: {0}'.format(record.amount_in_words(liquidacion_total, currency_id))
            record.rem_computable = rem_computable
            record.nombre_afp = nombre_afp
            record.nombre_empresa = nombre_empresa
            record.tipo_doc = tipo_doc
            record.fecha_cese_texto = fecha_cese_texto
            _logger.info(">>> [ULTIMO CONTRATO] CTS total: %s", cts_por_abonar_total_monto)
            _logger.info(">>> [ULTIMO CONTRATO] Gratificación total: %s", gratificacion_por_abonar_total_monto)
            _logger.info(">>> [ULTIMO CONTRATO] Vacaciones totales: %s", vacaciones_por_abonar_total_monto)
            _logger.info(">>> [ULTIMO CONTRATO] Liquidación total: %s", liquidacion_total)

    # def calcular_articulo_57(self, emp_id, monto_lbs, gratificacion_trunca, vacaciones_truncas):
    #     """
    #     Calcula la compensación del Artículo 57° del Decreto Supremo N° 001-97-TR.
    #
    #     - Solo se ejecuta si `monto_lbs` es mayor a 0.
    #     - Calcula la renta acumulada del 2025.
    #     - Determina la 5ta categoría hasta marzo y la diferencia con la acumulada.
    #     """
    #
    #     _logger.info("Iniciando cálculo del Artículo 57° para el empleado %s", emp_id.name)
    #
    #     # Obtener montos personalizados desde los datos personales del empleado
    #     monto_art_57 = emp_id.monto_art_57  # Campo en el modelo hr.employee
    #     renta_5ta_art_57 = emp_id.renta_5ta_art_57  # Campo en el modelo hr.employee
    #
    #     _logger.info("Monto Art. 57° registrado: %s", monto_art_57)
    #     _logger.info("Renta 5ta Art. 57° registrada: %s", renta_5ta_art_57)
    #
    #     # 🔹 Paso 1: Calcular la renta acumulada del 2025
    #     renta_acumulada_2025 = (
    #             emp_id.ingreso_enero + emp_id.ingreso_febrero + emp_id.ingreso_marzo +
    #             gratificacion_trunca + vacaciones_truncas + monto_art_57
    #     )
    #
    #     _logger.info("Renta acumulada del 2025: %s", renta_acumulada_2025)
    #
    #     # 🔹 Paso 2: Calcular 5ta categoría hasta marzo basado en la nómina
    #     regla_5ta_categoria = self.env.ref('hr_payroll_community.hr_salary_rule_5TA')
    #     renta_5ta_hasta_marzo = regla_5ta_categoria.calcular_monto(renta_acumulada_2025)
    #
    #     _logger.info("Monto de 5ta hasta marzo: %s", renta_5ta_hasta_marzo)
    #
    #     # 🔹 Paso 3: Acumulación de 5ta categoría descontada hasta la fecha
    #     renta_5ta_acumulada = emp_id.renta_5ta_enero + emp_id.renta_5ta_febrero
    #
    #     _logger.info("5ta acumulada (enero + febrero): %s", renta_5ta_acumulada)
    #
    #     # 🔹 Paso 4: Determinar la diferencia de 5ta categoría para el Art. 57°
    #     renta_5ta_para_art_57 = renta_5ta_hasta_marzo - renta_5ta_acumulada
    #
    #     _logger.info("Renta 5ta determinada para Art. 57°: %s", renta_5ta_para_art_57)
    #
    #     # 🔹 Paso 5: Determinar el neto final del Art. 57°
    #     neto_art_57 = monto_art_57 - renta_5ta_para_art_57
    #
    #     _logger.info("Neto final del Artículo 57°: %s", neto_art_57)
    #
    #     return {
    #         'monto_art_57': monto_art_57,
    #         'renta_5ta_art_57': renta_5ta_art_57,
    #         'renta_acumulada_2025': renta_acumulada_2025,
    #         'renta_5ta_hasta_marzo': renta_5ta_hasta_marzo,
    #         'renta_5ta_para_art_57': renta_5ta_para_art_57,
    #         'neto_art_57': neto_art_57,
    #     }

    employee_id = fields.Many2one(
        comodel_name='hr.employee',
        string='Empleado'
    )
    fch_ingreso = fields.Date(
        string='Fecha de ingreso',
        compute='_compute_ultimo_contrato',
    )
    fch_cese = fields.Date(
        string='Fecha de cese',
        compute='_compute_ultimo_contrato',
    )
    tiempo_servicio = fields.Char(
        string='Tiempo de servicio',
        compute='_compute_ultimo_contrato',
    )
    departure_reason = fields.Char(
        string='Motivo de cese',
        compute='_compute_ultimo_contrato',
    )
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        compute='_compute_ultimo_contrato',
    )
    sueldo_basico = fields.Monetary(
        string='Sueldo basico',
        compute='_compute_ultimo_contrato',
    )
    asignacion_familiar = fields.Monetary(
        string='Asignación familiar',
        compute='_compute_ultimo_contrato',
    )
    hora_extra_prom = fields.Monetary(
        string='Promedio horas extras',
        compute='_compute_ultimo_contrato',
    )
    bono_prom = fields.Monetary(
        string='Promedio bonificaciones',
        compute='_compute_ultimo_contrato',
    )
    sub_total = fields.Monetary(
        string='Promedio bonificaciones',
        compute='_compute_ultimo_contrato',
    )
    grat_prom = fields.Monetary(
        string='Promedio gratificación',
        compute='_compute_ultimo_contrato',
    )
    total = fields.Monetary(
        string='Total',
        compute='_compute_ultimo_contrato',
    )
    cts_abonada = fields.Char(
        string='CTS abonada',
        compute='_compute_ultimo_contrato',
    )
    cts_por_abonar = fields.Char(
        string='CTS por abonar',
        compute='_compute_ultimo_contrato',
    )
    cts_por_abonar_meses = fields.Char(
        string='CTS por abonar meses',
        compute='_compute_ultimo_contrato',
    )
    cts_por_abonar_meses_formula = fields.Char(
        string='CTS por abonar meses formula',
        compute='_compute_ultimo_contrato',
    )
    cts_por_abonar_meses_monto = fields.Monetary(
        string='CTS por abonar meses monto',
        compute='_compute_ultimo_contrato',
    )
    cts_por_abonar_dias = fields.Char(
        string='CTS por abonar dias',
        compute='_compute_ultimo_contrato',
    )
    cts_por_abonar_dias_formula = fields.Char(
        string='CTS por abonar dias formula',
        compute='_compute_ultimo_contrato',
    )
    cts_por_abonar_dias_monto = fields.Monetary(
        string='CTS por abonar dias monto',
        compute='_compute_ultimo_contrato',
    )
    cts_descuento_dias = fields.Integer(
        string='CTS descuento dias',
        compute='_compute_ultimo_contrato',
    )
    cts_descuento_dias_texto = fields.Char(
        string='CTS descuento dias en texto',
        compute='_compute_ultimo_contrato',
    )
    cts_descuento_formula = fields.Char(
        string='CTS descuento formula',
        compute='_compute_ultimo_contrato',
    )
    cts_descuento_monto = fields.Monetary(
        string='CTS descuento monto',
        compute='_compute_ultimo_contrato',
    )
    cts_por_abonar_total_monto = fields.Monetary(
        string='CTS por abonar total monto',
        compute='_compute_ultimo_contrato',
    )
    gratificacion_por_abonar = fields.Char(
        string='Gratificación por abonar',
        compute='_compute_ultimo_contrato',
    )
    gratificacion_por_abonar_meses = fields.Char(
        string='Gratificación por abonar meses',
        compute='_compute_ultimo_contrato',
    )
    gratificacion_por_abonar_meses_formula = fields.Char(
        string='Gratificación por abonar meses formula',
        compute='_compute_ultimo_contrato',
    )
    gratificacion_por_abonar_meses_monto = fields.Monetary(
        string='Gratificación por abonar meses monto',
        compute='_compute_ultimo_contrato',
    )
    gratificacion_por_abonar_dias = fields.Char(
        string='Gratificación por abonar dias',
        compute='_compute_ultimo_contrato',
    )
    gratificacion_por_abonar_dias_formula = fields.Char(
        string='Gratificación por abonar dias formula',
        compute='_compute_ultimo_contrato',
    )
    gratificacion_por_abonar_dias_monto = fields.Monetary(
        string='Gratificación por abonar dias monto',
        compute='_compute_ultimo_contrato',
    )
    gratificacion_descuento_dias = fields.Integer(
        string='Gratificación descuento dias',
        compute='_compute_ultimo_contrato',
    )
    gratificacion_descuento_dias_texto = fields.Char(
        string='Gratificación descuento dias texto',
        compute='_compute_ultimo_contrato',
    )
    gratificacion_descuento_formula = fields.Char(
        string='Gratificación descuento formula',
        compute='_compute_ultimo_contrato',
    )
    gratificacion_descuento_monto = fields.Monetary(
        string='Gratificación descuento monto',
        compute='_compute_ultimo_contrato',
    )
    gratificacion_por_abonar_bonificacion = fields.Monetary(
        string='Gratificación por abonar bonificacion',
        compute='_compute_ultimo_contrato',
    )
    gratificacion_por_abonar_total_monto = fields.Monetary(
        string='Gratificación por abonar total monto',
        compute='_compute_ultimo_contrato',
    )
    vacaciones_por_abonar = fields.Char(
        string='Vacaciones por abonar',
        compute='_compute_ultimo_contrato',
    )
    vacaciones_por_abonar_anos = fields.Char(
        string='Vacaciones por abonar años',
        compute='_compute_ultimo_contrato',
    )
    vacaciones_por_abonar_anos_formula = fields.Char(
        string='Vacaciones por abonar años formula',
        compute='_compute_ultimo_contrato',
    )
    vacaciones_por_abonar_anos_monto = fields.Monetary(
        string='Vacaciones por abonar años monto',
        compute='_compute_ultimo_contrato',
    )
    vacaciones_por_abonar_meses = fields.Char(
        string='Vacaciones por abonar meses',
        compute='_compute_ultimo_contrato',
    )
    vacaciones_por_abonar_meses_formula = fields.Char(
        string='Vacaciones por abonar meses formula',
        compute='_compute_ultimo_contrato',
    )
    vacaciones_por_abonar_meses_monto = fields.Monetary(
        string='Vacaciones por abonar meses monto',
        compute='_compute_ultimo_contrato',
    )
    vacaciones_por_abonar_dias = fields.Char(
        string='Vacaciones por abonar dias',
        compute='_compute_ultimo_contrato',
    )
    vacaciones_por_abonar_dias_formula = fields.Char(
        string='Vacaciones por abonar dias formula',
        compute='_compute_ultimo_contrato',
    )
    vacaciones_por_abonar_dias_monto = fields.Monetary(
        string='Vacaciones por abonar dias monto',
        compute='_compute_ultimo_contrato',
    )
    vacaciones_por_abonar_subtotal_monto = fields.Monetary(
        string='Vacaciones por abonar subtotal monto',
        compute='_compute_ultimo_contrato',
    )
    vacaciones_por_abonar_afp_monto = fields.Monetary(
        string='Vacaciones por abonar AFP monto',
        compute='_compute_ultimo_contrato',
    )
    vacaciones_por_abonar_total_monto = fields.Monetary(
        string='Vacaciones por abonar total monto',
        compute='_compute_ultimo_contrato',
    )
    liquidacion_total = fields.Monetary(
        string='Liquiedacion total',
        compute='_compute_ultimo_contrato',
    )
    liquidacion_total_texto = fields.Char(
        string='Liquiedacion total texto',
        compute='_compute_ultimo_contrato',
    )
    rem_computable = fields.Monetary(
        string='Rem. computable',
        compute='_compute_ultimo_contrato',
    )
    nombre_afp = fields.Char(
        string='Nombre AFP',
        compute='_compute_ultimo_contrato',
    )
    nombre_empresa = fields.Char(
        string='Nombre Empresa',
        compute='_compute_ultimo_contrato',
    )
    tipo_doc = fields.Char(
        string='Tipo documento',
        compute='_compute_ultimo_contrato',
    )
    fecha_cese_texto = fields.Char(
        string='Fecha cese texto',
        compute='_compute_ultimo_contrato',
    )
    vacaciones_anteriores = fields.Char(
        string='Vacaciones anteriores',
        compute='_compute_ultimo_contrato',
    )

    def liquidar(self):
        return self.env.ref('hr_payroll_community.liquidacion_report_action').report_action(self)

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)

    def amount_in_words(self, monto, currency_id):
        amount_base, amount = divmod(monto, 1)
        amount = round(amount, 2)
        amount = int(round(amount * 100, 2))

        lang_code = self.env.context.get('lang') or self.env.user.lang
        lang = self.env['res.lang'].search([('code', '=', lang_code)])
        words = num2words(amount_base, lang=lang.iso_code)
        result = '%(words)s Y %(amount)02d/100 %(currency_label)s' % {
            'words': words,
            'amount': amount,
            'currency_label': currency_id.name == 'PEN' and 'SOLES' or currency_id.currency_unit_label,
        }
        return result.upper()

    def get_vacaciones_anteriores(self):
        return eval(self.vacaciones_anteriores)