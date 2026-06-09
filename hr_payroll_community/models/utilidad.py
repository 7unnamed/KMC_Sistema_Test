# -*- coding: utf-8 -*-

import math

from num2words import num2words

from odoo import api, models, fields
from odoo.exceptions import UserError
import logging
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


class Utilidad(models.Model):
    _name = "utilidad"
    _description = "Utilidades"
    _order = "employee_id"

    def _default_ano(self):
        ano_actual = fields.Datetime.now().year
        ano_id = self.env['ano'].search([
            ('name', '=', str(ano_actual))
        ])
        if not ano_id:
            for x in range(-1, 2):
                ano = str(ano_actual + x)
                nuevo_ano_id = self.env['ano'].search([
                    ('name', '=', ano)
                ])
                if not nuevo_ano_id:
                    nuevo_ano_id = self.env['ano'].create({
                        'name': ano,
                    })
                    if not ano_id and ano_actual == int(ano):
                        ano_id = nuevo_ano_id
        return ano_id

    employee_id = fields.Many2one(
        comodel_name='hr.employee',
        string='Empleado'
    )
    ano_id = fields.Many2one(
        comodel_name='ano',
        string='Año',
        default=_default_ano,
    )

    # EMPLEADOR
    razon_social = fields.Char(
        string='Razón Social',
    )
    ruc = fields.Char(
        string='RUC',
    )
    domicilio = fields.Char(
        string='Domicilio',
    )
    rep_lega = fields.Char(
        string='Representante Legal',
    )
    tipo_doc_rep_legal = fields.Char(
        string='Tipo doc',
    )
    num_doc_rep_legal = fields.Char(
        string='Num doc',
    )

    # TRABAJADOR
    ape_nom = fields.Char(
        string='Apellidos y Nombres',
    )
    tipo_doc_trab = fields.Char(
        string='Tipo doc trab',
    )
    num_doc_trab = fields.Char(
        string='Num doc trab',
    )
    dias_laborados = fields.Integer(
        string='Días laborados',
    )
    tot_rem_anual = fields.Monetary(
        string='Total remuneración anual',
    )
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
    )
    base = fields.Monetary(
        string='Base',
    )
    tasa = fields.Float(
        string='Tasa',
        digits=(16, 2)
    )
    tot_dias = fields.Integer(
        string='Total días',
    )
    fac_dias = fields.Float(
        string='Factor días',
    )
    tot_rem = fields.Monetary(
        string='Total remuneración',
    )
    fac_rem = fields.Float(
        string='Factor remuneración',
    )
    part_dias = fields.Monetary(
        string='Utilidad función días',
    )
    part_rem = fields.Monetary(
        string='Utilidad función remuneración',
    )
    part_anual = fields.Monetary(
        string='Utilidad total',
    )
    part_tot = fields.Monetary(
        string='Participación total',
    )
    total_texto = fields.Char(
        string='Total texto',
    )
    retjud_porcentaje = fields.Float(
        string='Retencion judicial porcentaje',
    )
    retjud_monto = fields.Monetary(
        string='Monto judicial',
    )
    part_anual_total = fields.Monetary(
        string='Neto a recibir',
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Compañía',
        default=lambda self: self.env.user.company_id,
    )
    fecha_utilidad = fields.Char(
        string='Fecha pago utilidad',
    )
    activo = fields.Boolean(
        string='Activo',
        related='employee_id.active',
    )
    tasa_impuesto_renta = fields.Float(string='Tasa impuesto renta (%)')
    retencion_ir = fields.Monetary(string='Retencion IR')
    neto_pagar = fields.Monetary(string='Neto a pagar')

    def generar_info(self, base, tasa, fch_emision, payslip_ids, tot_dias, fac_dias, tot_rem, fac_rem):
        for record in self:
            razon_social = False
            ruc = False
            domicilio = False
            rep_lega = False
            tipo_doc_rep_legal = False
            num_doc_rep_legal = False
            ape_nom = False
            tipo_doc_trab = False
            num_doc_trab = False
            dias_laborados = False
            tot_rem_anual = False
            currency_id = False
            part_dias = 0
            part_rem = 0
            part_anual = 0

            contract_id = record.env['hr.contract'].search([
                ('employee_id', '=', record.employee_id.id),
            ], order='date_start desc', limit=1)
            if contract_id:
                # EMPLEADOR
                company_partner_id = contract_id.company_id.partner_id
                representante_id = contract_id.company_id.representante_id
                razon_social = contract_id.company_id.name.upper() if contract_id.company_id else ''
                ruc = contract_id.company_id.vat
                domicilio = '{0} - {1}'.format(
                    company_partner_id.street.upper() if company_partner_id.street else '',
                    company_partner_id.l10n_pe_district.name.upper() if company_partner_id.l10n_pe_district else '',
                )
                rep_lega = representante_id.name.upper() if representante_id else ''
                tipo_doc_rep_legal = representante_id.l10n_latam_identification_type_id.name.upper() if representante_id.l10n_latam_identification_type_id else ''
                num_doc_rep_legal = representante_id.vat

                # TRABAJADOR
                employee_id = record.employee_id
                ape_nom = employee_id.name.upper()
                tipo_doc_trab = employee_id.identification_type_id.name
                num_doc_trab = employee_id.identification_id
                employee_payslip_ids = payslip_ids.filtered(lambda x: x.employee_id == employee_id)
                dias_laborados = record.get_dias_laborados(employee_payslip_ids)
                tot_rem_anual = record.get_tot_rem_anual(employee_payslip_ids)
                currency_id = contract_id.currency_id

                part_dias = record.get_part_dias(dias_laborados, fac_dias)
                part_rem = record.get_part_rem(tot_rem_anual, fac_rem)
                part_anual = part_dias + part_rem

            fecha_utilidad = '{0}, {1} de {2} del {3}'.format(
                contract_id.company_id.partner_id.l10n_pe_district.name.title() if contract_id.company_id.partner_id.l10n_pe_district else '',
                fch_emision.day,
                MESES[fch_emision.month].title(),
                fch_emision.year,
            )

            retencion_ir = self.my_round(part_anual * record.tasa_impuesto_renta / 100,2)
            neto_pagar = self.my_round(part_anual - retencion_ir,2)
            retjud_porcentaje = record.get_retjud()
            retjud_monto = self.my_round(neto_pagar * retjud_porcentaje / 100,2)
            part_anual_total = self.my_round(neto_pagar - retjud_monto,2)

            # ---------------------------------------
            # LOGS DETALLADOS
            # ---------------------------------------
            _logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
            _logger.info("📊 CÁLCULO DE RETENCIONES")
            _logger.info("Partner / Registro: %s", record.display_name)

            _logger.info("💰 part_anual: %s", part_anual)
            _logger.info("📌 tasa_impuesto_renta: %s %%", record.tasa_impuesto_renta)
            _logger.info("➡️ retencion_ir: %s", retencion_ir)

            _logger.info("💵 neto_pagar: %s", neto_pagar)

            _logger.info("⚖️ retjud_porcentaje: %s %%", retjud_porcentaje)
            _logger.info("➡️ retjud_monto: %s", retjud_monto)

            _logger.info("✅ part_anual_total (final): %s", part_anual_total)
            _logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

            record.razon_social = razon_social
            record.ruc = ruc
            record.domicilio = domicilio
            record.rep_lega = rep_lega
            record.tipo_doc_rep_legal = tipo_doc_rep_legal
            record.num_doc_rep_legal = num_doc_rep_legal
            record.ape_nom = ape_nom
            record.tipo_doc_trab = tipo_doc_trab
            record.num_doc_trab = num_doc_trab
            record.dias_laborados = dias_laborados
            record.tot_rem_anual = tot_rem_anual
            record.currency_id = currency_id
            record.base = base
            record.tasa = self.my_round(tasa * 100, 2)
            record.part_tot = tasa * base
            record.tot_dias = tot_dias
            record.fac_dias = fac_dias
            record.tot_rem = tot_rem
            record.fac_rem = fac_rem
            record.part_dias = part_dias
            record.part_rem = part_rem
            record.part_anual = part_anual
            record.total_texto = '{0}'.format(record.amount_in_words(part_anual_total, record.currency_id))
            record.retjud_porcentaje = retjud_porcentaje
            record.retjud_monto = retjud_monto
            record.part_anual_total = part_anual_total
            record.fecha_utilidad = fecha_utilidad
            record.retencion_ir = retencion_ir
            record.neto_pagar = neto_pagar

    def get_retjud(self):
        return 0

    def liquidar(self):
        return self.env.ref('hr_payroll_community.utilidad_report_action').report_action(self)

    def get_utilidad_cuadro(self, ano_id):
        utilidad_cuadro_id = self.env['utilidad.cuadro'].search([
            ('ano_id', '=', ano_id.id),
        ])
        if not utilidad_cuadro_id:
            raise UserError(
                'No se ha configurado el cuadro de utilidades para el año {0}'.format(ano_id.name))
        base = utilidad_cuadro_id.base
        tasa = self.my_round(utilidad_cuadro_id.tasa / 100, 2)
        fch_emision = utilidad_cuadro_id.fch_emision
        return base, tasa, fch_emision

    def get_dias_laborados(self, employee_payslip_ids):
        dias_laborados = sum(employee_payslip_ids.line_ids.filtered(
            lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_payslip_rule_DT_UTI')
        ).mapped('total'))
        return dias_laborados

    def get_tot_rem_anual(self, employee_payslip_ids):
        tot_rem_anual = sum(employee_payslip_ids.line_ids.filtered(
            lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_payslip_rule_REM_UTI')
        ).mapped('total'))
        return tot_rem_anual

    def get_tot_dias(self, payslip_ids):
        tot_dias = sum(payslip_ids.line_ids.filtered(
            lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_payslip_rule_DT_UTI')
        ).mapped('total'))
        return tot_dias

    def get_fac_dias(self, base, tasa, tot_dias):
        if tot_dias:
            return ((base * tasa) / 2) / tot_dias
        return 0

    def get_tot_rem(self, payslip_ids):
        tot_rem = sum(payslip_ids.line_ids.filtered(
            lambda x: x.salary_rule_id == self.env.ref('hr_payroll_community.hr_payslip_rule_REM_UTI')
        ).mapped('total'))
        return tot_rem

    def get_fac_rem(self, base, tasa, tot_rem):
        if tot_rem:
            return ((base * tasa) / 2) / tot_rem
        return 0

    def get_part_dias(self, dias_laborados, fac_dias):
        part_dias = dias_laborados * fac_dias
        return part_dias

    def get_part_rem(self, tot_rem_anual, fac_rem):
        part_rem = tot_rem_anual * fac_rem
        return part_rem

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
