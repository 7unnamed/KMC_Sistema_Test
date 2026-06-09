# -*- coding: utf-8 -*-

import math
from datetime import date

import dateutil.parser
import calendar

from num2words import num2words
from dateutil.relativedelta import relativedelta

from odoo import api, models, fields
import logging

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


class Cts(models.Model):
    _name = "cts"
    _order = "ano_id desc, periodo desc"

    contract_id = fields.Many2one(
        comodel_name='hr.contract',
        string='Contrato',
    )
    name = fields.Char(string='CTS')
    ano_id = fields.Many2one(
        comodel_name='ano',
        string='Año'
    )
    periodo = fields.Selection(selection=[
        ('nov_abr', 'Noviembre - Abril'),
        ('may_oct', 'Mayo - Octubre'),
    ], string='Período')
    fch_deposito = fields.Date(string='Fecha depósito')

    # SE GRABARAN LOS DATOS EN CHAR Y NO EN MANY2ONE O RELATED XQ NECESITO QUE QUEDEN ESTATICOS EN EL TIEMPO
    # EMPLEADOR
    razon_social = fields.Char(string='Razón Social')
    ruc = fields.Char(string='RUC')
    domicilio = fields.Char(string='Domicilio')
    rep_lega = fields.Char(string='Representante Legal')
    tipo_doc_rep_legal = fields.Char(string='Tipo doc')
    num_doc_rep_legal = fields.Char(string='Num doc')
    # TRABAJADOR
    ape_nom = fields.Char(string='Apellidos y Nombres')
    tipo_doc_trab = fields.Char(string='Tipo doc trab')
    num_doc_trab = fields.Char(string='Num doc trab')
    posicion = fields.Char(string='Posición')
    ent_bancaria = fields.Char(string='Entidad bancaria')
    cuenta_bancaria = fields.Char(string='Cuenta bancaria')
    # INFORMACION
    sueldo_basico = fields.Monetary(string='Sueldo básico')
    asignacion_familiar = fields.Monetary(string='Asignación familiar')
    promedio_bon = fields.Monetary(string='Promedio bonificaciones')
    promedio_hor = fields.Monetary(string='Promedio horas extra')
    grat = fields.Monetary(string='1/6 Última gratificación')
    base_imponible = fields.Monetary(string='Base imponible')
    base_imponible_x4 = fields.Monetary(string='Base imponible x4')
    tiempo_computo = fields.Char(string='Tiempo de cómputo')
    ina_desc = fields.Char(string='Inasistencias y/o dsctos')
    # IMPORTE
    calculo_formula = fields.Char(string='Cálculo fórmula')
    calculo_monto = fields.Monetary(string='Cálculo monto')
    descuento_monto = fields.Monetary(string='Descuento monto')
    importe_depositado = fields.Monetary(string='Importe depositado')
    fch_deposito_texto = fields.Char(string='Fecha depósito texto')
    total_texto = fields.Char(string='Total texto')
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        related='contract_id.currency_id',
    )
    employee_id = fields.Many2one(
        comodel_name='hr.employee',
        related='contract_id.employee_id',
        string='Empleado',
    )
    fecha_cambio = fields.Date(string='Fecha tipo de cambio')
    tipo_cambio = fields.Float(string='Importe tipo de cambio')
    importe_dolares = fields.Float(string='Importe dolares')
    fecha_ingreso = fields.Date(string='Fecha ingreso')
    fecha_cts = fields.Char(string='Fecha CTS')

    def generar_pago(self):
        identification_type_id = self.env['l10n_latam.identification.type'].search([
            ('l10n_pe_vat_code', '=', '1')
        ], limit=1)

        for record in self:
            vat = record.num_doc_trab
            if not vat:
                raise UserError('El empleado no tiene configurado el número de documento.')

            partner_id = self.env['res.partner'].search([
                ('vat', '=', vat),
                ('type', '=', 'contact'),
            ])
            if len(partner_id) > 1:
                raise UserError('Existe más de 1 contacto con el número de documento %s' % vat)
            if not partner_id:
                partner_id = self.env['res.partner'].create({
                    'name': record.ape_nom,
                    'vat': vat,
                    'type': 'contact',
                    'l10n_latam_identification_type_id': record.contract_id.employee_id.identification_type_id.id or identification_type_id.id,
                })

            if not record.cuenta_bancaria:
                raise UserError('El empleado no tiene cuenta bancaria registrada.')

            bank_account = self.env['res.partner.bank'].search([
                ('acc_number', '=', record.cuenta_bancaria),
            ], limit=1)

            if bank_account and bank_account.partner_id != partner_id:
                raise UserError('La cuenta %s ya está registrada con otro contacto: %s' % (
                    record.cuenta_bancaria, bank_account.partner_id.name
                ))

            if not bank_account:
                bank = self.env['res.bank'].search([
                    ('name', 'ilike', record.ent_bancaria)
                ], limit=1)
                bank_account = self.env['res.partner.bank'].create({
                    'acc_number': record.cuenta_bancaria,
                    'bank_id': bank.id if bank else False,
                    'partner_id': partner_id.id,
                    'currency_id': record.currency_id.id,
                })

            journal = self.env['account.journal'].search([
                ('bank_id', '=', bank_account.bank_id.id),
                ('currency_id', '=', record.currency_id.id),
            ], limit=1)

            account_id, tipo_pago = self.env['salary.advance'].get_payroll_account(
                record.contract_id.employee_id.renta_sunat)

            data = {
                'payment_type': 'outbound',
                'partner_type': 'supplier',
                'partner_id': partner_id.id,
                'amount': record.importe_depositado,
                'date': fields.Date.context_today(self),
                'nota': record.name,
                'tipo_pago': tipo_pago,
                'partner_bank_id': bank_account.id,
                'subtipo_pago': 'CTS',
            }

            if journal:
                data['journal_id'] = journal.id
            if account_id:
                data['destination_account_id'] = account_id.id

            self.env['account.payment'].create(data)

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Éxito',
                'message': 'Pago CTS generado correctamente.',
                'sticky': True,
            }
        }

    def descargar_cts(self):
        return self.env.ref('hr_payroll_community.cts_report_action').report_action(self)

    @api.onchange('ano_id', 'periodo', 'fch_deposito')
    def _calculo_cts(self):
        if self.ano_id and self.periodo and self.fch_deposito:
            self.fecha_ingreso = self.contract_id.first_contract_date
            # Busco la ultima planilla para ver los rangos de fecha inicial y final
            employee_id = self.contract_id.employee_id
            domain = self._get_domain_payslip(employee_id)

            planilla_anterior = self.env['hr.payslip'].search(
                domain, order='date_from desc', limit=1
            )
            if self.periodo == 'may_oct':
                self.name = 'Mayo {0} - Octubre {0}'.format(self.ano_id.name)
                fch_inicio_cts = dateutil.parser.parse('{0}-05-01'.format(self.ano_id.name)).date()
                fch_fin_cts = dateutil.parser.parse('{0}-10-31'.format(self.ano_id.name)).date()
                fch_fin_cts_planilla = dateutil.parser.parse('{0}-10-{1}'.format(self.ano_id.name, planilla_anterior.date_to.day)).date()
                fch_ult_grat = dateutil.parser.parse('{0}-06-{1}'.format(self.ano_id.name, planilla_anterior.date_from.day)).date()
                fecha_cambio = dateutil.parser.parse('{0}-10-31'.format(self.ano_id.name)).date()
                fch_his_inicial = dateutil.parser.parse('{0}-04-{1}'.format(self.ano_id.name, planilla_anterior.date_from.day)).date()
            else:
                self.name = 'Noviembre {0} - Abril {1}'.format(int(self.ano_id.name) - 1, self.ano_id.name)
                fch_inicio_cts = dateutil.parser.parse('{0}-11-01'.format(int(self.ano_id.name) - 1)).date()
                fch_fin_cts = dateutil.parser.parse('{0}-04-30'.format(self.ano_id.name)).date()
                fch_fin_cts_planilla = dateutil.parser.parse('{0}-4-{1}'.format(self.ano_id.name, planilla_anterior.date_to.day)).date()
                fch_ult_grat = dateutil.parser.parse('{0}-11-{1}'.format(int(self.ano_id.name) - 1, planilla_anterior.date_from.day)).date()
                fecha_cambio = dateutil.parser.parse('{0}-04-30'.format(self.ano_id.name)).date()
                fch_his_inicial = dateutil.parser.parse('{0}-10-{1}'.format(int(self.ano_id.name) - 1, planilla_anterior.date_from.day)).date()
            self.fecha_cambio = fecha_cambio
            self.tipo_cambio = self.obtener_tipo_cambio()
            # EMPLEADOR
            company_partner_id = self.contract_id.company_id.partner_id
            representante_id = self.contract_id.company_id.representante_id
            self.razon_social = company_partner_id.name.upper()
            self.ruc = company_partner_id.vat
            self.domicilio = '{0} - {1}'.format(company_partner_id.street.upper(), company_partner_id.l10n_pe_district.name.upper())
            self.rep_lega = representante_id.name.upper()
            self.tipo_doc_rep_legal = representante_id.l10n_latam_identification_type_id.name.upper()
            self.num_doc_rep_legal = representante_id.vat
            # TRABAJADOR
            employee_bank_id = employee_id.bank_account_ids.filtered(lambda x: x.hr_tipo_mov == 'CTS')
            self.ape_nom = employee_id.name
            self.tipo_doc_trab = employee_id.identification_type_id.name
            self.num_doc_trab = employee_id.identification_id
            self.posicion = employee_id.job_title
            self.ent_bancaria = employee_bank_id.bank_id.name if employee_bank_id else ''
            self.cuenta_bancaria = employee_bank_id.acc_number if employee_bank_id else ''
            # INFORMACION
            sueldo_basico = self.contract_id.wage
            for line in self.contract_id.sueldo_ids.filtered(lambda x: x.fecha_fin):
                if line.fecha_inicio < fch_fin_cts < line.fecha_fin:
                    sueldo_basico = line.sueldo
            self.sueldo_basico = sueldo_basico
            asignacion_familiar_value = float(
                self.env['ir.config_parameter'].sudo().get_param('asignacion_familiar', default=113.0))
            asignacion_familiar = asignacion_familiar_value if self.employee_id.asignacion_familiar else 0
            self.asignacion_familiar = asignacion_familiar
            # --- Cálculo de promedios ---
            promedio_bon = 0
            promedio_hor = 0

            _logger.info("🧩 [CTS DEBUG] Buscando planilla para %s", employee_id.name)
            _logger.info("🧩 date_to esperada: %s", fch_fin_cts_planilla + relativedelta(years=1))
            _logger.info("🧩 date_to planilla anterior: %s", planilla_anterior.date_to)
            _logger.info("🧩 Fecha inicio CTS: %s | Fecha fin CTS: %s", fch_inicio_cts, fch_fin_cts)

            domain = self._get_domain_payslip(employee_id)
            domain += [('date_to', '=', fch_fin_cts_planilla)]

            planilla_id = self.env['hr.payslip'].search(domain)



            if planilla_id:
                _logger.info("📄 [CTS] Analizando planilla usada para cálculo de promedios → %s", planilla_id.name)

                # Obtener las líneas históricas de bono y hora
                historicos = planilla_id.historico_ids
                if self.contract_id.reingreso and self.contract_id.first_contract_date:
                    fecha_ingreso = self.contract_id.first_contract_date

                    _logger.info("🔁 Reingreso detectado desde %s", fecha_ingreso)

                    total_bonos = 0
                    total_horas = 0
                    meses_validos = 0

                    _logger.info("🚀 === INICIO CÁLCULO PROMEDIOS REINGRESO ===")
                    _logger.info("👤 Empleado: %s", employee_id.name)
                    _logger.info("📅 Fecha ingreso: %s", fecha_ingreso)
                    _logger.info("📅 Fecha inicio histórico: %s", fch_his_inicial)

                    for x in range(0, 6):
                        fecha_eval = fch_his_inicial + relativedelta(months=x)

                        _logger.info("🔎 Mes [%s] → Evaluando fecha: %s", x, fecha_eval)

                        if fecha_eval < fecha_ingreso - relativedelta(months=1):
                            _logger.info("⛔ Saltado (antes de reingreso)")
                            continue

                        domain = self._get_domain_payslip(employee_id)
                        domain += [('date_from', '=', fecha_eval)]

                        _logger.info("🔍 Dominio: %s", domain)

                        planilla = self.env['hr.payslip'].search(domain, limit=1)

                        if not planilla:
                            _logger.warning("⚠️ No se encontró planilla para %s", fecha_eval)
                            continue

                        meses_validos += 1

                        _logger.info(
                            "✅ Planilla encontrada → ID: %s | Nombre: %s | Fecha: %s",
                            planilla.id,
                            planilla.name,
                            planilla.date_from
                        )

                        # BONOS
                        bonos_mes = planilla.line_ids.filtered(lambda l: l.salary_rule_id.code == 'bono')
                        total_bonos_mes = sum(bonos_mes.mapped('total'))

                        if bonos_mes:
                            _logger.info("💰 BONOS del mes:")
                            for b in bonos_mes:
                                _logger.info(
                                    "   ▫ %s | Total: %s",
                                    b.name,
                                    b.total
                                )
                        else:
                            _logger.info("⚠️ Sin bonos en este mes")

                        # HORAS
                        horas_mes = planilla.line_ids.filtered(lambda l: l.salary_rule_id.code == 'HE001')
                        total_horas_mes = sum(horas_mes.mapped('total'))

                        if horas_mes:
                            _logger.info("⏱️ HORAS EXTRA del mes:")
                            for h in horas_mes:
                                _logger.info(
                                    "   ▫ %s | Total: %s",
                                    h.name,
                                    h.total
                                )
                        else:
                            _logger.info("⚠️ Sin horas extra en este mes")

                        # acumulado
                        total_bonos += total_bonos_mes
                        total_horas += total_horas_mes

                        _logger.info("📊 Acumulado bonos: %s", total_bonos)
                        _logger.info("📊 Acumulado horas: %s", total_horas)
                        _logger.info("📦 Meses válidos hasta ahora: %s", meses_validos)

                    # evitar división por 0
                    meses_validos = meses_validos or 1

                    _logger.info("📌 TOTAL BONOS FINAL: %s", total_bonos)
                    _logger.info("📌 TOTAL HORAS FINAL: %s", total_horas)
                    _logger.info("📌 MESES VÁLIDOS FINAL: %s", meses_validos)

                    promedio_bon = total_bonos / meses_validos
                    promedio_hor = total_horas / meses_validos

                    _logger.info("🎯 PROMEDIO BONOS FINAL: %s", promedio_bon)
                    _logger.info("🎯 PROMEDIO HORAS FINAL: %s", promedio_hor)
                    _logger.info("🏁 === FIN CÁLCULO PROMEDIOS REINGRESO ===")

                    _logger.info("📊 Reingreso → meses: %s | bonos: %s | horas: %s",
                                 meses_validos, promedio_bon, promedio_hor)

                else:
                    bonos = historicos.filtered(lambda x: x.salary_rule_id.tipo == 'bono')
                    horas = historicos.filtered(lambda x: x.salary_rule_id.tipo == 'hora')

                    # --- LOG DETALLADO DE BONOS ---
                    if bonos:
                        _logger.info("🔹 Detalle de BONIFICACIONES para %s:", employee_id.name)
                        for b in bonos:
                            _logger.info(
                                "   ▫ Regla: %-25s | Tipo: %-6s | Promedio: %.2f | Total: %.2f | Fecha: %s",
                                b.salary_rule_id.name,
                                b.salary_rule_id.tipo,
                                b.promedio,
                                b.total,
                                getattr(b, 'fecha', 'N/A')
                            )
                    else:
                        _logger.info("⚠️ No se encontraron líneas de bono para %s.", employee_id.name)

                    # --- LOG DETALLADO DE HORAS ---
                    if horas:
                        _logger.info("🔹 Detalle de HORAS EXTRA para %s:", employee_id.name)
                        for h in horas:
                            _logger.info(
                                "   ▫ Regla: %-25s | Tipo: %-6s | Promedio: %.2f | Total: %.2f | Fecha: %s",
                                h.salary_rule_id.name,
                                h.salary_rule_id.tipo,
                                h.promedio,
                                h.total,
                                getattr(h, 'fecha', 'N/A')
                            )
                    else:
                        _logger.info("⚠️ No se encontraron líneas de horas extra para %s.", employee_id.name)

                    # Calcular promedios finales
                    promedio_bon = sum(bonos.mapped('promedio'))
                    promedio_hor = sum(horas.mapped('promedio'))

                _logger.info("📊 [CTS] Empleado: %s", employee_id.name)
                _logger.info("    Promedio bonificaciones total: %.2f", promedio_bon)
                _logger.info("    Promedio horas extra total: %.2f", promedio_hor)
                _logger.info("    Planilla usada: %s", planilla_id.name)

            else:
                _logger.warning("⚠️ [CTS] No se encontró planilla válida para %s.", employee_id.name)

            self.promedio_bon = promedio_bon
            self.promedio_hor = promedio_hor
            grat = 0
            domain = self._get_domain_payslip(employee_id)
            domain += [('date_from', '=', fch_ult_grat)]

            planilla_id = self.env['hr.payslip'].search(domain)
            print('fch_ult_grat', fch_ult_grat)
            if planilla_id:
                grat = planilla_id.line_ids.filtered(lambda x: x.code == 'GRATPROP').total / 6
            self.grat = grat
            base_imponible = sueldo_basico + asignacion_familiar + promedio_bon + promedio_hor + grat
            print(promedio_bon, 'promedio bon', promedio_hor, 'hor', fch_inicio_cts)
            base_imponible_x4 = sueldo_basico + asignacion_familiar + promedio_bon + promedio_hor
            self.base_imponible = base_imponible
            self.base_imponible_x4 = self.my_round(base_imponible_x4 * 4, 0)
            # tiempo_computo = '6 MESES'
            # tot_periodo = 6
            # if self.contract_id.first_contract_date > fch_inicio_cts:
            #     dias = calendar.monthrange(int(self.ano_id.name), self.contract_id.first_contract_date.month)[1] - self.contract_id.first_contract_date.day + 1
            #     r = relativedelta(fch_fin_cts, self.contract_id.first_contract_date + relativedelta(days=dias - 1))
            #     meses = r.months
            #     if r.days == 30:
            #         meses += 1
            #     if dias >= 30:
            #         meses += 1
            #         dias = 0
            #     if not dias:
            #         tiempo_computo = '{0} MESES'.format(meses)
            #     else:
            #         tiempo_computo = '{0} MESES Y {1} DIAS'.format(meses, dias)
            #     dias = self.my_round(dias / 30, 2)
            #     tot_periodo = meses + dias
            # self.tiempo_computo = tiempo_computo
            # TIEMPO DE CÓMPUTO
            # TIEMPO DE CÓMPUTO AJUSTADO AUTOMÁTICAMENTE
            # TIEMPO DE CÓMPUTO AJUSTADO CON FEBRERO FORZADO A 30
            tiempo_computo = '6 MESES'
            tot_periodo = 6.0

            fecha_ingreso = self.contract_id.first_contract_date
            _logger.info("Fecha de ingreso: %s", fecha_ingreso)
            _logger.info("Fecha de corte de CTS: %s", fch_fin_cts)

            if fecha_ingreso and fecha_ingreso > fch_inicio_cts:
                anio = fecha_ingreso.year
                mes = fecha_ingreso.month
                dia = fecha_ingreso.day

                # Usar días normales del mes, excepto si es febrero (mes 2), forzar 30
                if mes == 2:
                    dias_mes = 30
                else:
                    dias_mes = calendar.monthrange(anio, mes)[1]

                dias_no_trab = dia - 1
                dias_laborados = dias_mes - dias_no_trab
                dias_frac =  self.my_round(((dias_laborados - 1) / 30.0 if dias_laborados == 31 else dias_laborados / 30.0) ,2)

                _logger.info("Mes ingreso: %d, Año ingreso: %d", mes, anio)
                _logger.info("Días en el mes (considerando febrero 30): %d", dias_mes)
                _logger.info("Días no trabajados (día ingreso - 1): %d", dias_no_trab)
                _logger.info("Días laborados: %d", dias_laborados)
                _logger.info("Fracción mes ingreso: %.10f", dias_frac)

                # Obtener meses completos posteriores a ingreso
                r = relativedelta(fch_fin_cts, fecha_ingreso)
                meses = r.months
                _logger.info("Meses completos después del ingreso: %d", meses)

                tot_periodo = meses + dias_frac
                if dias_no_trab == 0:
                    tiempo_computo = '{} MESES'.format(meses + 1)
                else:
                    tiempo_computo = '{} MESES Y {} DIAS'.format(meses, int(dias_laborados))

            self.tiempo_computo = tiempo_computo
            _logger.info("Total periodo computable para CTS: %.10f", tot_periodo)
            print(tiempo_computo, 'empleado', employee_id.name, self.contract_id.first_contract_date,fch_inicio_cts)

            # Inasistencias
            inasistencias = 0

            fecha_ingreso = self.contract_id.first_contract_date

            for x in range(0, 6):
                fecha_eval = fch_his_inicial + relativedelta(months=x)

                # 🔥 CLAVE: cortar meses anteriores al reingreso
                if self.contract_id.reingreso and fecha_eval < fecha_ingreso:
                    _logger.info("⛔ Saltando %s por reingreso (%s)", fecha_eval, fecha_ingreso)
                    continue

                domain = self._get_domain_payslip(employee_id)
                domain += [
                    ('date_from', '=', fecha_eval),
                ]

                _logger.info("📅 Mes [%s] → Evaluando fecha: %s", x, fecha_eval)
                _logger.info("🔍 Dominio usado: %s", domain)

                planilla_anterior = self.env['hr.payslip'].search(
                    domain, order='date_from desc', limit=1
                )

                if planilla_anterior:
                    _logger.info(
                        "✅ Planilla encontrada → ID: %s | Nombre: %s | Fecha: %s",
                        planilla_anterior.id,
                        planilla_anterior.name,
                        planilla_anterior.date_from
                    )

                    lineas_inasist = planilla_anterior.line_ids.filtered(lambda l: l.code == 'INASISTD')

                    monto_mes = sum(lineas_inasist.mapped('total'))

                    _logger.info("📉 INASISTD del mes: %s", monto_mes)

                    inasistencias += monto_mes

                    _logger.info("➕ Acumulado hasta ahora: %s", inasistencias)

                else:
                    _logger.warning("⚠️ No se encontró planilla para fecha: %s", fecha_eval)

            self.ina_desc = str(int(inasistencias))

            _logger.info("🎯 TOTAL INASISTENCIAS FINAL: %s", self.ina_desc)

            # IMPORTE
            self.calculo_formula = '{0:,.2f} / 12 x {1:,.2f}'.format(base_imponible, tot_periodo)
            calculo_monto = base_imponible / 12 * tot_periodo
            self.calculo_monto = calculo_monto
            descuento_monto = self.my_round(base_imponible / 360 * inasistencias, 2)
            self.descuento_monto = descuento_monto
            importe_depositado = calculo_monto - descuento_monto
            self.importe_depositado = importe_depositado
            self.importe_dolares = importe_depositado / self.tipo_cambio if self.tipo_cambio else 0
            self.total_texto = '{0}'.format(self.amount_in_words(importe_depositado, self.currency_id))
            self.fecha_cts = '{0}, {1} de {2} del {3}'.format(
                self.contract_id.company_id.partner_id.l10n_pe_district.name.title() if self.contract_id.company_id.partner_id.l10n_pe_district else '',
                self.fch_deposito.day,
                MESES[self.fch_deposito.month].title(),
                self.fch_deposito.year,
            )



    def _get_cts_date_range(self, fch_inicio_cts, fch_fin_cts):
        """
        Retorna el rango real de fechas a considerar en CTS,
        respetando reingreso.
        """
        fecha_inicio = fch_inicio_cts

        if self.contract_id.reingreso and self.contract_id.first_contract_date:
            fecha_inicio = max(fch_inicio_cts, self.contract_id.first_contract_date)

        return fecha_inicio, fch_fin_cts

    def _get_domain_payslip(self, employee_id):
        domain = [
            ('employee_id', '=', employee_id.id),
        ]

        if self.contract_id.reingreso:
            domain += [
                ('contract_id', '=', self.contract_id.id),
                ('date_to', '>=', self.contract_id.first_contract_date),  # 🔥 CLAVE
            ]

        return domain

    def get_promedio_bono(self, planilla_id):
        return sum(planilla_id.historico_ids.filtered(lambda x: x.salary_rule_id.tipo == 'bono').mapped('promedio'))

    def obtener_tipo_cambio(self):
        currency_usd_id = self.env.ref('base.USD')
        return self.env['res.currency.rate'].search([
            ('currency_id', '=', currency_usd_id.id),
            ('name', '=', self.fecha_cambio),
        ]).rate_pe

    @api.onchange('fch_deposito')
    def _onchange_fch_deposito(self):
        if self.fch_deposito:
            self.fch_deposito_texto = '{0} DE {1} DEL {2}'.format(
                self.fch_deposito.day,
                MESES[self.fch_deposito.month],
                self.fch_deposito.year,
            )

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



