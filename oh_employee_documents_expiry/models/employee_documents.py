# -*- coding: utf-8 -*-
from datetime import datetime, date, timedelta
from odoo import models, fields, api, _
from odoo.exceptions import Warning


class HrEmployeeDocument(models.Model):
    _name = 'hr.employee.document'
    _description = 'HR documentos Empleados'

    def mail_reminder(self):
        """Sending document expiry notification to employees."""

        now = datetime.now() + timedelta(days=1)
        # date_now = now.date()
        date_now = fields.Date.today()
        match = self.search([])
        for i in match:
            if i.expiry_date:
                if i.notification_type == 'single':
                    exp_date = fields.Date.from_string(i.expiry_date)
                    print('exp_date :',exp_date)
                    # if date_now == exp_date:
                    if date_now == i.expiry_date:

                        mail_content = "  Hola  " + i.employee_ref.name + ",<br>Tu documento " + i.name + " va a vencer " + \
                                       str(i.expiry_date) + ".por favor actualizar"
                        main_content = {
                            'subject': _('Documento-%s Expira en %s') % (i.name, i.expiry_date),
                            'author_id': self.env.user.partner_id.id,
                            'body_html': mail_content,
                            'email_to': i.employee_ref.work_email,
                        }
                        self.env['mail.mail'].create(main_content).send()
                elif i.notification_type == 'multi':
                    exp_date = fields.Date.from_string(i.expiry_date) - timedelta(days=i.before_days)
                    if date_now == exp_date or date_now == i.expiry_date: #on Expire date and few days(As it set) before expire date
                        print('mail send started before few')
                        mail_content = "  Hola  " + i.employee_ref.name + ",<br>tu documento " + i.name + \
                                       " expira en " + str(i.expiry_date) + \
                                       ". por favor actualizar"
                        main_content = {
                            'subject': _('Documento-%s Expira en %s') % (i.name, i.expiry_date),
                            'author_id': self.env.user.partner_id.id,
                            'body_html': mail_content,
                            'email_to': i.employee_ref.work_email,
                        }
                        self.env['mail.mail'].create(main_content).send()
                elif i.notification_type == 'everyday':
                    exp_date = fields.Date.from_string(i.expiry_date) - timedelta(days=i.before_days)
                    # if date_now >= exp_date and date_now == i.expiry_date:
                    if date_now >= exp_date or date_now == i.expiry_date:

                        print('Everyday till START sending')

                        mail_content = "  Hello  " + i.employee_ref.name + ",<br>Your Document " + i.name + \
                                       " is going to expire on " + str(i.expiry_date) + \
                                       ". Please renew it before expiry date"
                        main_content = {
                            'subject': _('Document-%s Expired On %s') % (i.name, i.expiry_date),
                            'author_id': self.env.user.partner_id.id,
                            'body_html': mail_content,
                            'email_to': i.employee_ref.work_email,
                        }
                        self.env['mail.mail'].create(main_content).send()
                elif i.notification_type == 'everyday_after':
                    exp_date = fields.Date.from_string(i.expiry_date) + timedelta(days=i.before_days)
                    # if date_now == exp_date and date_now == i.expiry_date:
                    if date_now <= exp_date or date_now == i.expiry_date:

                        print('Every day after START sending')
                        mail_content = "  Hello  " + i.employee_ref.name + ",<br>Your Document " + i.name + \
                                       " is expired on " + str(i.expiry_date) + \
                                       ". Please renew it "
                        main_content = {
                            'subject': _('Document-%s Expired On %s') % (i.name, i.expiry_date),
                            'author_id': self.env.user.partner_id.id,
                            'body_html': mail_content,
                            'email_to': i.employee_ref.work_email,
                        }
                        self.env['mail.mail'].create(main_content).send()
                else:
                    exp_date = fields.Date.from_string(i.expiry_date) - timedelta(days=7)
                    # if date_now >= exp_date:
                    if date_now == exp_date:
                        mail_content = "  Hello  " + i.employee_ref.name + ",<br>Your Document " + i.name + \
                                       " is going to expire on " + \
                                       str(i.expiry_date) + ". Please renew it before expiry date"
                        main_content = {
                            'subject': _('Document-%s Expired On %s') % (i.name, i.expiry_date),
                            'author_id': self.env.user.partner_id.id,
                            'body_html': mail_content,
                            'email_to': i.employee_ref.work_email,
                        }
                        self.env['mail.mail'].create(main_content).send()

    @api.constrains('expiry_date')
    def check_expr_date(self):
        for each in self:
            if each.expiry_date:
                exp_date = fields.Date.from_string(each.expiry_date)
                if exp_date < date.today():
                    raise Warning('Your Document Is Expired.')

    name = fields.Char(string='Nro de Documento', required=True, copy=False, help='You can give your'
                                                                                 'Document number.')
    description = fields.Text(string='Descripción', copy=False, help="Description")
    issue_date = fields.Date(string='Fecha Emisión ', default=fields.datetime.now(), help="Date of issue", copy=False)
    expiry_date = fields.Date(string='Fecha Vencimiento', copy=False, help="Date of expiry")
    employee_ref = fields.Many2one('hr.employee', invisible=1, copy=False)
    doc_attachment_id = fields.Many2many('ir.attachment', 'doc_attach_rel', 'doc_id', 'attach_id3', string="Attachment",
                                         help='You can attach the copy of your document', copy=False)
    document_type = fields.Many2one('document.type', string="Tipo Documento", help="Document type")
    before_days = fields.Integer(string="Dias", help="How many number of days before to get the notification email")
    notification_type = fields.Selection([
        ('single', 'Notification on expiry date'),
        ('multi', 'Notification before few days'),
        ('everyday', 'Everyday till expiry date'),
        ('everyday_after', 'Notification on and after expiry')
    ], string='Notification Type')


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    def _document_count(self):
        for each in self:
            document_ids = self.env['hr.employee.document'].sudo().search([('employee_ref', '=', each.id)])
            each.document_count = len(document_ids)

    def document_view(self):
        self.ensure_one()
        domain = [
            ('employee_ref', '=', self.id)]
        return {
            'name': _('Documentos'),
            'domain': domain,
            'res_model': 'hr.employee.document',
            'type': 'ir.actions.act_window',
            'view_id': False,
            'view_mode': 'tree,form',
            'help': _('''<p class="oe_view_nocontent_create">
                           Click to Create for New Documents
                        </p>'''),
            'limit': 80,
            'context': "{'default_employee_ref': %s}" % self.id
        }

    document_count = fields.Integer(compute='_document_count', string='# Documentos')


class HrEmployeeAttachment(models.Model):
    _inherit = 'ir.attachment'

    doc_attach_rel = fields.Many2many('hr.employee.document', 'doc_attachment_id', 'attach_id3', 'doc_id',
                                      string="Attachment", invisible=1)
    attach_rel = fields.Many2many('hr.document', 'attach_id', 'attachment_id3', 'document_id',
                                  string="Attachment", invisible=1)
