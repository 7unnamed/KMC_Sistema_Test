from odoo import models, fields, api

RENTA_SELECTION = [
    ('RENTA_5TA', 'Renta 5ta Cat'),
    ('RENTA_4TA', 'Renta 4ta Cat')
]

GENDER_SELECTION = [
    ('male', 'Masculino'),
    ('female', 'Femenino'),
    ('other', 'Otro')
]
CERTIFICATE_SELECTION = [
    ('primaria', 'Primaria'),
    ('secundaria', 'Secundaria'),
    ('tecnico_incompleto', 'Tecnico incompleto'),
    ('tecnico_completo','Tecnico completo'),
    ('bachiller', 'Bachiller'),
    ('titulado','Titulado'),
    ('licenciado', 'Licenciado'),
    ('master', 'Master'),
    ('doctorado','Doctorado'),
    ('other', 'Other')
]
SISTEMA_PENSION = [
    ('afp', 'AFP'),
    ('onp', 'ONP'),
]

ESTADO_CIVIL = [
    ('soltero', 'SOLTERO'),
    ('casado', 'CASADO'),
]

ESTADO_FAMILIA = [
    ('papa', 'PAPA'),
    ('mama', 'MAMA'),
]

class HrFamilyInfo(models.Model):
    _name = 'hr.family.info'
    _inherit = 'phone.validation.mixin'
    _description = 'Employee Family Information'

    identification_id = fields.Char('Nro. Doc')
    name = fields.Char('Apellidos y nombres', required='1')
    gender = fields.Selection(GENDER_SELECTION, 'Sexo')
    renta_sunat = fields.Selection(RENTA_SELECTION, 'Impuesto a la renta', help='* Rentas del Trabajo (Cuarta y/o Quinta categoría): si eres trabajador independiente o dependiente y tu ingreso anual es superior a 7 UIT S/ 30,100.00, deberás pagar impuesto a la renta.')
    birthday = fields.Date('Fec. Nac.')
    relation_id = fields.Many2one('hr.employee.relation', 'Parentesco')
    street = fields.Char('Dir.')
    mobile = fields.Char('Telefono.')
    certificate = fields.Selection(CERTIFICATE_SELECTION, 'Grado Estudio', groups="hr.group_hr_user")
    employee_id = fields.Many2one('hr.employee', string="Employee", help='Select corresponding Employee',
                                  invisible=1)
    country_id = fields.Many2one(
        'res.country', 'Nationality (Country)', related='employee_id.country_id')

    @api.onchange('mobile', 'country_id')
    def _onchange_mobile_validation(self):
        if self.mobile:
            self.mobile = self.phone_format(self.mobile)


class HrEmployeeRelation(models.Model):
    _name = 'hr.employee.relation'
    _description = 'Relation'

    name = fields.Char('Name')
    abbreviation = fields.Char('Abbreviation')


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    spouse_identification_id = fields.Char('DNI/C.E.')
    family_ids = fields.One2many( 'hr.family.info', 'employee_id', string='Parientes', help='Family Information')
    nivel_estudio = fields.Selection(CERTIFICATE_SELECTION, string='Nivel de Estudio', groups="hr.group_hr_user", tracking=True)
    sistema_pension = fields.Selection(SISTEMA_PENSION, 'Sistema de Pensión', default='onp', groups="hr.group_hr_user", tracking=True)

    direccion = fields.Char('Dirección.')
    celular = fields.Char('Cel.Personal.')
    email_personal = fields.Char('Email.Personal.')
    asignacion_familiar = fields.Boolean('Asignación Familiar')
    seguro_vida_ley = fields.Boolean('Seguro de Vida Ley')
    essalud = fields.Boolean('Essalud')
    eps = fields.Boolean('EPS')
    sctr = fields.Boolean('SCTR')
    epp = fields.Boolean('EPP')
    botas = fields.Boolean('Botas')
    polo = fields.Boolean('Polo')
    casco = fields.Boolean('Casco')
    guantes = fields.Boolean('Guantes')
    lentes = fields.Boolean('Lentes')
    tapones_de_oido = fields.Boolean('Tapones de Oído')
    bank_account_ids = fields.One2many('res.employee.bank','employee_id', string="Datos Bancarios")
    fecha_emision_dni  = fields.Date('Fecha Emision DNI')
    fecha_vencimiento_dni  = fields.Date('Fecha Vencimiento DNI')
    estado_civil  = fields.Selection(ESTADO_CIVIL, 'Estado Civil')
    estudios  = fields.Char('Estudios')
    postgrado = fields.Char('Postgrado')
    estado_familia  = fields.Selection(ESTADO_FAMILIA, 'Papá/Mamá')    
    departure_reason = fields.Selection(selection_add = [
        ('finish_test', 'Término de periodo de prueba'),
        ('finish_contract', 'Fin de contrato'),
        ('fired_mutuo', 'Mutuo disenso')])

class HrDepartureWizard(models.TransientModel):
    _inherit = 'hr.departure.wizard'

    departure_reason = fields.Selection(selection_add = [
        ('finish_test', 'Término de periodo de prueba'),
        ('finish_contract', 'Fin de contrato'),
        ('fired_mutuo', 'Mutuo disenso')])

    
