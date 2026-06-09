# -*- coding: utf-8 -*-

from dateutil import relativedelta
from dateutil import tz
import pandas as pd
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from odoo.addons.resource.models.resource import HOURS_PER_DAY
from datetime import datetime, timedelta
import pytz


class HrOverTime(models.Model):
    _name = 'hr.overtime'
    _description = "Horas Extras"
    _inherit = ['mail.thread']

    def _get_employee_domain(self):
        employee = self.env['hr.employee'].search(
            [('user_id', '=', self.env.user.id)], limit=1)
        domain = [('id', '=', employee.id)]
        if self.env.user.has_group('hr.group_hr_user'):
            domain = []
        return domain

    def _default_employee(self):
        return self.env['hr.employee'].search([('user_id', '=', self.env.uid)], limit=1)

    @api.onchange('days_no_tmp')
    def _onchange_days_no_tmp(self):
        self.days_no = self.days_no_tmp

    name = fields.Char('Name', readonly=True)
    employee_id = fields.Many2one('hr.employee', string='Colaborador',
                                  domain=_get_employee_domain, default=lambda self: self.env.user.employee_id.id, required=True)
    department_id = fields.Many2one('hr.department', string="Departamento",
                                    related="employee_id.department_id")
    currency_id = fields.Many2one('res.currency', string='Moneda', required=True,
                                  default=lambda self: self.env.user.company_id.currency_id)
    job_id = fields.Many2one('hr.job', string="Job", related="employee_id.job_id")
    manager_id = fields.Many2one('res.users', string="Supervisor",
                                 related="employee_id.parent_id.user_id", store=True)
    current_user = fields.Many2one('res.users', string="Usuario Actual",
                                   related='employee_id.user_id',
                                   default=lambda self: self.env.uid,
                                   store=True)
    current_user_boolean = fields.Boolean()
    project_id = fields.Many2one('project.project', string="Proyecto")
    project_manager_id = fields.Many2one('res.users', string="Jefe de Proyecto")
    contract_id = fields.Many2one('hr.contract', string="Contrato",
                                  related="employee_id.contract_id",
                                  )
    date_from = fields.Datetime('Desde')
    date_to = fields.Datetime('Hasta')
    days_no_tmp = fields.Float('Horas', compute="_get_days", store=True)
    days_no = fields.Float('No. de Días', store=True)
    desc = fields.Text('Descripcion')
    state = fields.Selection([('draft', 'Borrador'),
                              ('f_approve', 'Pre-Aprobado'),
                              ('approved', 'Aprobado'),
                              ('refused', 'Rechazado')], string="Estado",
                             default="draft")
    cancel_reason = fields.Text('Motivo Rechazo')
    leave_id = fields.Many2one('hr.leave.allocation',
                               string="ID")
    attchd_copy = fields.Binary('Evidencia')
    attchd_copy_name = fields.Char('Nombre')
    type = fields.Selection([('cash', 'Cash'), ('leave', 'leave')], default="cash", required=True, string="Tipo")
    overtime_type_id = fields.Many2one('overtime.type', domain="[('type','=',type),('duration_type','=', "
                                                               "duration_type)]")
    public_holiday = fields.Char(string='Feriado', readonly=True)
    attendance_ids = fields.Many2many('hr.attendance', string='Asistencia')
    work_schedule = fields.One2many(
        related='employee_id.resource_calendar_id.attendance_ids')
    global_leaves = fields.One2many(
        related='employee_id.resource_calendar_id.global_leave_ids')
    duration_type = fields.Selection([('hours', 'Horas'), ('days', 'Días')], string="Tipo duración", default="hours",
                                     required=True)
    cash_hrs_amount = fields.Float(string='Monto de horas extras', readonly=True)
    cash_day_amount = fields.Float(string='Monto de días extras', readonly=True)
    payslip_paid = fields.Boolean('Pagado en Boleta', readonly=True)
    horas_extras_bonifacion = fields.Boolean('¿Es Bonificacion Extra por horario?')

    # Horas Extras MOSEL
    horas_al_100 = fields.Boolean(string='¿Son HE 100%?')
    hrs_25  = fields.Float(string='T. HORAS 25%', store=True)
    hrs_35  = fields.Float(string='T. HORAS 35%', store=True)
    hrs_100  = fields.Float(string='T. HORAS 100%', store=True)
    sueldo_basico = fields.Monetary(string="Sueldo Básico", related="contract_id.wage", tracking=True, store=True)

    tasa_hora = fields.Monetary( string="Tasa por hora", tracking=True, related="contract_id.over_hour", store=True)
    tasa_25 = fields.Monetary( string="Tasa Por HE 25%", tracking=True, store=True)
    tasa_35 = fields.Monetary( string="Tasa Por HE 35%", tracking=True, store=True)
    tasa_100 = fields.Monetary( string="Tasa Por HE 100%", tracking=True, store=True)
    importe_he = fields.Monetary( string="Importe de H.E.", tracking=True, store=True)

    

    
    #Bonificaciones Extras
    bonifacion_extra_1 = fields.Float(string='Bonificación Extra 1 (00am-02am)', readonly=True)
    bonifacion_extra_2 = fields.Float(string='Bonificación Extra 2 (02am-04am)', readonly=True)
    bonifacion_extra_3 = fields.Float(string='Bonificación Extra 3 (04am-06am)', readonly=True)
    importe_bonifaciones = fields.Monetary( string="Importe de Bonificacion.", tracking=True, store=True)

    account_analytic_id = fields.Many2one("account.analytic.account", string="Obra/Pryecto")

    # @api.depends('current_user')
    # def check_current_user(self):
    # for i in self:
    # if self.env.user.id == self.employee_id.user_id.id:
    #     i.update({
    #         'current_user_boolean': True,
    #     })

    @api.onchange('employee_id')
    def _get_defaults(self):
        for sheet in self:
            if sheet.employee_id:
                sheet.update({
                    'department_id': sheet.employee_id.department_id.id,
                    'job_id': sheet.employee_id.job_id.id,
                    'manager_id': sheet.sudo().employee_id.parent_id.user_id.id,
                })

    @api.depends('project_id')
    def _get_project_manager(self):
        for sheet in self:
            if sheet.project_id:
                sheet.update({
                    'project_manager_id': sheet.project_id.user_id.id,
                })

    @api.depends('date_from', 'date_to')
    @api.onchange('horas_extras_bonifacion','horas_al_100')
    def _get_days(self):
        for recd in self:
            if recd.date_from and recd.date_to:
                if recd.date_from > recd.date_to:
                    raise ValidationError('La fecha de inicio debe ser anterior a la fecha de finalización')
        for sheet in self:
            if sheet.date_from and sheet.date_to:
                start_dt = fields.Datetime.from_string(sheet.date_from)
                finish_dt = fields.Datetime.from_string(sheet.date_to)
                s = finish_dt - start_dt
                difference = relativedelta.relativedelta(finish_dt, start_dt)
                hours = difference.hours
                minutes = difference.minutes
                days_in_mins = s.days * 24 * 60
                hours_in_mins = hours * 60
                days_no = ((days_in_mins + hours_in_mins + minutes) / (24 * 60))
                diff = sheet.date_to - sheet.date_from
                days, seconds = diff.days, diff.seconds
                hours =  float(str(difference.hours) + "." + str(difference.minutes))
                #Traer HEX
                _hrs_25 = 0.00
                _hrs_35 = 0.00
                _hrs_100 = 0.00
                _tasa_diaria = sheet.tasa_hora
                _tasa_25 = 0.00
                _tasa_35 = 0.00
                _tasa_100 = 0.00
                if sheet.horas_al_100 : 
                        _hrs_100 = hours   
                        _tasa_25 = 0.00
                        _tasa_35 = 0.00
                        _tasa_100 = (_tasa_diaria * _hrs_100) * 2
                        
                else:
                    if hours > 0 and hours <=2:
                            _hrs_25=hours
                            _tasa_25 = (_tasa_diaria * _hrs_25) * 1.25
                    elif hours > 2 :
                            _hrs_25 = 2
                            _tasa_25 = (_tasa_diaria * _hrs_25) * 1.25
                            _hrs_35=hours - 2
                            _tasa_35 = (_tasa_diaria * _hrs_35) * 1.35
               
                #Traer Bonificacion
                local_zone = pytz.timezone('America/Lima')
                hora1 = sheet.date_from.astimezone(local_zone)
                hora2 = sheet.date_to.astimezone(local_zone)
                

                # Convertir las cadenas de texto en objetos de fecha
                fecha1 = hora1
                fecha2 = hora2

                # Calcular la diferencia entre las dos fechas
                diferencia = abs(fecha2 - fecha1)

                # Obtener los tres rangos de horas y minutos
                rango1 = []
                rango2 = []
                rango3 = []
                hora = datetime.strptime("00:00", "%H:%M")
                while hora <= datetime.strptime("06:00", "%H:%M"):
                    if hora <= datetime.strptime("01:59", "%H:%M"):
                        rango1.append(hora.time())
                    elif hora <= datetime.strptime("03:59", "%H:%M"):
                        rango2.append(hora.time())
                    else:
                        rango3.append(hora.time())
                    hora += timedelta(minutes=1)

                # Contar las horas y los minutos dentro de cada rango
                horas_rango1 = 0
                horas_rango2 = 0
                horas_rango3 = 0
                for i in range(diferencia.seconds // 60):
                    hora_minuto = (fecha1 + timedelta(minutes=i)).time()
                    if hora_minuto in rango1:
                        horas_rango1 += 1
                    elif hora_minuto in rango2:
                        horas_rango2 += 1
                    elif hora_minuto in rango3:
                        horas_rango3 += 1

                # Mostrar los resultados Total Horas Extras por bonificación
                
                hrs_bonifacion_extra_1 = float(str(horas_rango1 // 60) + "." + str(horas_rango1 % 60))
                hrs_bonifacion_extra_2 = float(str(horas_rango2 // 60) + "." + str(horas_rango2 % 60))
                hrs_bonifacion_extra_3 = float(str(horas_rango3 // 60) + "." + str(horas_rango3 % 60))
                
                _importe_he=(_tasa_25 + _tasa_35 + _tasa_100)
                
                _bonifacion_extra_1 = 0
                _bonifacion_extra_2 = 0
                _bonifacion_extra_3 = 0
                _total_bonifacion = 0

                if hrs_bonifacion_extra_1 > 0:
                    if _importe_he > 45:
                      _bonifacion_extra_1 = _importe_he - 45
                    else:
                      _bonifacion_extra_1 =  45 - _importe_he

                if hrs_bonifacion_extra_2 > 0:
                    if (_bonifacion_extra_1 + _importe_he) > 65:
                        _bonifacion_extra_2 = (_bonifacion_extra_1 + _importe_he) - 65
                    else:
                        _bonifacion_extra_2 =  65 - (_bonifacion_extra_1 + _importe_he)

                if hrs_bonifacion_extra_3 > 0:
                    if  (_bonifacion_extra_1 + _bonifacion_extra_2 + _importe_he) > 85:
                        _bonifacion_extra_3 = (_bonifacion_extra_1 + _bonifacion_extra_2 + _importe_he) - 85
                    else:
                        _bonifacion_extra_3 =  85 - (_bonifacion_extra_1 + _bonifacion_extra_2 + _importe_he)
  
                
                _total_bonifacion =( _bonifacion_extra_1 + _bonifacion_extra_2 + _bonifacion_extra_3) 


               
                sheet.update({
                    'days_no_tmp': hours if sheet.duration_type == 'hours' else days_no,
                    'hrs_25': _hrs_25 if sheet.duration_type == 'hours' else days_no,
                    'hrs_35': _hrs_35 if sheet.duration_type == 'hours' else days_no,
                    'hrs_100': _hrs_100 if sheet.duration_type == 'hours' else days_no,
                    'tasa_25': _tasa_25 if sheet.duration_type == 'hours' else days_no,
                    'tasa_35': _tasa_35 if sheet.duration_type == 'hours' else days_no,
                    'tasa_100': _tasa_100 if sheet.horas_al_100 else 0,
                    'bonifacion_extra_1' : _bonifacion_extra_1 if sheet.horas_extras_bonifacion  else 0,
                    'bonifacion_extra_2' : _bonifacion_extra_2 if sheet.horas_extras_bonifacion  else 0,
                    'bonifacion_extra_3' : _bonifacion_extra_3 if sheet.horas_extras_bonifacion  else 0,
                    'importe_he': _importe_he if sheet.duration_type == 'hours' else days_no,
                    'importe_bonifaciones': _total_bonifacion  if sheet.horas_extras_bonifacion  else 0,
                })

    def submit_to_f(self):
        overtime_ids = self.filtered(lambda x: x.state == 'draft')
        return overtime_ids.sudo().write({
            'state': 'f_approve'
        })

        # # notification to employee
        # recipient_partners = [(4, self.current_user.partner_id.id)]
        # body = "Su solicitud de tiempo extra en espera de aprobación financiera .."
        # msg = _(body)
        # # if self.current_user:
        # #     self.message_post(body=msg, partner_ids=recipient_partners)
        #
        # # notification to finance :
        # group = self.env.ref('account.group_account_invoice', False)
        # recipient_partners = []
        # # for recipient in group.users:
        # #     recipient_partners.append((4, recipient.partner_id.id))
        #
        # body = "Obtiene un nuevo tiempo en lugar de la solicitud del empleado : " + str(
        #     self.employee_id.name)
        # msg = _(body)
        # # self.message_post(body=msg, partner_ids=recipient_partners)
        # return self.sudo().write({
        #     'state': 'f_approve'
        # })

    def approve(self):
        overtime_ids = self.filtered(lambda x: x.state == 'f_approve')
        for overtime_id in overtime_ids:
            if overtime_id.overtime_type_id.type == 'leave':
                if overtime_id.duration_type == 'days':
                    holiday_vals = {
                        'name': 'Overtime',
                        'holiday_status_id': overtime_id.overtime_type_id.leave_type.id,
                        'number_of_days': overtime_id.days_no_tmp,
                        'notes': overtime_id.desc,
                        'holiday_type': 'employee',
                        'employee_id': overtime_id.employee_id.id,
                        'state': 'validate',
                    }
                else:
                    day_hour = overtime_id.days_no_tmp / HOURS_PER_DAY
                    holiday_vals = {
                        'name': 'Overtime',
                        'holiday_status_id': overtime_id.overtime_type_id.leave_type.id,
                        'number_of_days': day_hour,
                        'notes': overtime_id.desc,
                        'holiday_type': 'employee',
                        'employee_id': overtime_id.employee_id.id,
                        'state': 'validate',
                    }
                holiday = overtime_id.env['hr.leave.allocation'].sudo().create(holiday_vals)
                overtime_id.leave_id = holiday.id

            # notification to employee :
            recipient_partners = [(4, overtime_id.current_user.partner_id.id)]
            body = "Su solicitud de tiempo en lugar ha sido aprobada ..."
            msg = _(body)
            # self.message_post(body=msg, partner_ids=recipient_partners)
            overtime_id.sudo().write({
                'state': 'approved',
            })

            # return {
            #     'name': _('Leave Adjust'),
            #     'context': {'default_til_id': self.id},
            #     'type': 'ir.actions.act_window',
            #     'res_model': 'leave.adjust',
            #     'view_id': self.env.ref('leave_management.leave_adjust_wizard_view',
            #                             False).id,
            #     'view_type': 'form',
            #     'view_mode': 'form',
            #     'target': 'new',
            # }

    def reject(self):
        overtime_ids = self.filtered(lambda x: x.state == 'f_approve')
        for overtime_id in overtime_ids:
            overtime_id.state = 'refused'
        # return {
        #     'name': _('Refuse Business Trip'),
        #     'context': {'default_overtime_id': self.id},
        #     'type': 'ir.actions.act_window',
        #     'res_model': 'refuse.wzrd',
        #     'view_id': self.env.ref('leave_management.refuse_wzrd_view',
        #                             False).id,
        #     'view_type': 'form',
        #     'view_mode': 'form',
        #     'target': 'new',
        # }

    @api.constrains('date_from', 'date_to')
    def _check_date(self):
        for req in self:
            domain = [
                ('date_from', '<=', req.date_to),
                ('date_to', '>=', req.date_from),
                ('employee_id', '=', req.employee_id.id),
                ('id', '!=', req.id),
                ('state', 'not in', ['refused']),
            ]
            nholidays = self.search_count(domain)
            if nholidays:
                raise ValidationError(_(
                    'No puede tener 2 solicitudes de horas extra que se superponen en el mismo día!'))

    @api.model
    def create(self, values):
        seq = self.env['ir.sequence'].next_by_code('hr.overtime') or '/'
        values['name'] = seq
        return super(HrOverTime, self.sudo()).create(values)

    def unlink(self):
        for overtime in self.filtered(
                lambda overtime: overtime.state != 'draft'):
            raise UserError(
                _('No puede eliminar una solicitud de TIL que no esté en estado de borrador.'))
        return super(HrOverTime, self).unlink()

    @api.onchange('date_from', 'date_to', 'employee_id')
    def _onchange_date(self):
        holiday = False
        if self.contract_id and self.date_from and self.date_to:
            for leaves in self.contract_id.resource_calendar_id.global_leave_ids:
                leave_dates = pd.date_range(leaves.date_from, leaves.date_to).date
                overtime_dates = pd.date_range(self.date_from, self.date_to).date
                for over_time in overtime_dates:
                    for leave_date in leave_dates:
                        if leave_date == over_time:
                            holiday = True
            if holiday:
                self.write({
                    'public_holiday': 'Tiene días feriados en su solicitud de horas extras.'})
            else:
                self.write({'public_holiday': ' '})
            hr_attendance = self.env['hr.attendance'].search(
                [('check_in', '>=', self.date_from),
                 ('check_in', '<=', self.date_to),
                 ('employee_id', '=', self.employee_id.id)])
            self.update({
                'attendance_ids': [(6, 0, hr_attendance.ids)]
            })


class HrOverTimeType(models.Model):
    _name = 'overtime.type'
    _description = "Tipo Horas Extras"

    name = fields.Char('Name')
    type = fields.Selection([('cash', 'Cash'),
                             ('leave', 'Leave ')], default='cash')

    duration_type = fields.Selection([('hours', 'Hora'), ('days', 'Días')], string="Tipo Duración", default="hours",
                                     required=True)
    leave_type = fields.Many2one('hr.leave.type', string='Tipo Salida', domain="[('id', 'in', leave_compute)]")
    leave_compute = fields.Many2many('hr.leave.type', compute="_get_leave_type")
    rule_line_ids = fields.One2many('overtime.type.rule', 'type_line_id')

    @api.onchange('duration_type')
    def _get_leave_type(self):
        dur = ''
        ids = []
        if self.duration_type:
            if self.duration_type == 'days':
                dur = 'day'
            else:
                dur = 'hour'
            leave_type = self.env['hr.leave.type'].search([('request_unit', '=', dur)])
            for recd in leave_type:
                ids.append(recd.id)
            self.leave_compute = ids


class HrOverTimeTypeRule(models.Model):
    _name = 'overtime.type.rule'
    _description = "Regla de tipo de horas extra de recursos humanos"

    type_line_id = fields.Many2one('overtime.type', string='Tipo Hora Extra')
    name = fields.Char('Nombre', required=True)
    from_hrs = fields.Float('Desde', required=True)
    to_hrs = fields.Float('Hasta', required=True)
    hrs_amount = fields.Float('Tasa', required=True)
