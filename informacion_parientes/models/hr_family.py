# -*- coding: utf-8 -*-

from odoo import models, fields, api

GENDER_SELECTION = [
    ('male', 'Masculino'),
    ('female', 'Femenino'),
    ('other', 'Otro')
]
SEGUR_LEY = [
    ('rimac', 'RIMAC'),
    ('pacifico', 'PACIFICO'),
    ('mapfre', 'MAPFRE'),
    ('positiva', 'LA POSITIVA'),
    ('interseguro', 'INTERSEGURO'),
]
EPS = [
    ('rimac', 'RIMAC'),
    ('pacifico', 'PACIFICO'),
    ('mapfre', 'MAPFRE'),
    ('positiva', 'LA POSITIVA'),
    ('interseguro', 'INTERSEGURO'),
]
SCTR = [
    ('rimac', 'RIMAC'),
    ('pacifico', 'PACIFICO'),
    ('mapfre', 'MAPFRE'),
    ('positiva', 'LA POSITIVA'),
    ('interseguro', 'INTERSEGURO'),
]

REGIMEN_SELECTION = [
    ('regimen_laboral', 'Régimen general'),
    ('728', 'D. LEG. N° 728'),
    ('micro', 'MICROPEMPRESA '),
    ('pequenia', 'PEQUEÑA EMPRESA'),
    ('agrario', 'AGRARIO'),
    ('mineros', 'MINEROS'),
    ('construccion', 'CONSTRUCCION CIVIL'),
    ('otros', 'OTROS'),
]

RENTA_SELECTION = [
    ('RENTA_5TA', 'Renta 5ta Cat'),
    ('RENTA_4TA', 'Renta 4ta Cat')
]


ESTUDIOS_SELECTION = [
    ('primaria', 'Primaria'),
    ('secundaria', 'Secundaria'),
    ('tecnico_completo', 'Tecnico Completo'),
    ('tecnico_incompleto', 'Técnico Incompleto'),
    ('bachiller', 'Bachiller'),
    ('titulado', 'Titulado'),
    ('licenciado', 'Licenciado'),
    ('master', 'Master'),
    ('doctorado', 'Doctorado'),
    ('otro', 'Otro')
]

AFP_PENSION = [
    ('habitat', 'Habitat AFP'),
    ('integra', 'Integra AFP'),
    ('prima', 'Prima AFP'),
    ('profuturo', 'Profuturo AFP'),
    ('habitat_mixto', 'Habitat Mixta AFP'),
    ('integra_mixto', 'Integra Mixta AFP'),
    ('prima_mixto', 'Prima Mixta AFP'),
    ('profuturo_mixto', 'Profuturo Mixta AFP')
]


SISTEMA_PENSION = [
    ('afp', 'AFP'),
    ('onp', 'ONP')
]

ESTADO_CIVIL = [
    ('soltero', 'SOLTERO'),
    ('casado', 'CASADO')
]

ESTADO_FAMILIA = [
    ('papa', 'PADRE'),
    ('mama', 'MADRE')
]

#Información Familiar
class HrFamilyInfo(models.Model):
    _name = 'hr.family.info'
    _inherit = 'phone.validation.mixin'
    _description = 'Información Familiar'

    identification_id = fields.Char(string='DNI/CE')
    name = fields.Char(string='Apellidos y nombres', required='1')
    gender = fields.Selection(selection=GENDER_SELECTION, string='Sexo')
    birthday = fields.Date(string='Fec.Nac.')
    relation_id = fields.Many2one('hr.employee.relation', string='Parentesco')
    street = fields.Char(string='Dir.')
    mobile = fields.Char(string='Telefono.')
    employee_id = fields.Many2one('hr.employee', string="Empleado", invisible=1)
    country_id = fields.Many2one('res.country', string='País', related='employee_id.country_id')
    edad = fields.Integer(string='Edad')
    ocupacion = fields.Char(string='Ocupación')
    trabajo = fields.Char(string='Trabajo')
    estudios = fields.Char(string='Estudios')
    essalud = fields.Boolean(string='Essalud')

    @api.onchange('mobile', 'country_id')
    def _onchange_mobile_validation(self):
        if self.mobile:
            self.mobile = self.phone_format(self.mobile)


class HrEmployeeRelation(models.Model):
    _name = 'hr.employee.relation'
    _description = 'Parentesco'

    name = fields.Char(string='Nombre')
    abbreviation = fields.Char(string='Abreviado')


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    #Datos Colaborador
    spouse_identification_id = fields.Char(string='DNI/C.E.')
    nivel_estudio = fields.Selection(selection = ESTUDIOS_SELECTION, string='Nivel de Estudio', groups="hr.group_hr_user")
    tipo = fields.Selection(selection=[
        ('av', 'Av.'),
        ('jr', 'Jr.'),
        ('calle', 'Calle'),
        ('block', 'Block'),
        ('carretera', 'Carretera'),
        ('malecon', 'Malecón'),
        ('plaza', 'Plaza'),
        ('parque', 'Parque'),
        ('otros', 'Otros'),
    ], string='Tipo')
    direccion = fields.Char(string='Dirección.')
    tipo_num = fields.Selection(selection=[
        ('nro', 'Nro'),
        ('km', 'Km'),
        ('mz', 'Mz'),
        ('int', 'Int'),
        ('dpto', 'Dpto'),
        ('lote', 'Lote'),
        ('sector', 'Sector'),
        ('etapa', 'Etapa'),
    ], string='Tipo núm.')
    num = fields.Char(string='Núm.')
    country_id = fields.Many2one(
        comodel_name='res.country',
        string='País',
        default=lambda self: self.env['res.country'].search([('code', '=', 'PE')], limit=1).id,
    )
    departamento_id = fields.Many2one(
        comodel_name='res.country.state',
        string='Departamento',
    )
    provincia_id = fields.Many2one(
        comodel_name='res.city',
        string='Provincia',
    )
    distrito_id = fields.Many2one(
        comodel_name='l10n_pe.res.city.district',
        string='Distrito',
    )
    celular = fields.Char(string='Cel.Personal.')
    email_personal = fields.Char(string='Email.Personal.')
    identification_type_id = fields.Many2one(
        comodel_name='l10n_latam.identification.type',
        string='Tipo de documento',
    )
    fecha_emision_dni = fields.Date(string='Fecha Emi. DNI')
    fecha_vencimiento_dni = fields.Date(string='Fecha Venc. DNI')
    estado_civil = fields.Selection(selection=ESTADO_CIVIL, string='Estado Civil')
    estudios = fields.Char(string='Estudios')
    postgrado = fields.Char(string='Postgrado')
    estado_familia = fields.Selection(selection=ESTADO_FAMILIA, string='Padre/Madre')

    #Datos Parientes
    family_ids = fields.One2many( 'hr.family.info', 'employee_id', string='Parientes')

    #Datos Bancarios
    bank_account_ids = fields.One2many('res.employee.bank','employee_id', string="Datos Bancarios")

    #Aportes y Deducciones
    renta_sunat = fields.Selection(
        selection=RENTA_SELECTION,
        string='Impuesto a la renta',
        help='* Rentas del Trabajo (Cuarta y/o Quinta categoría): si eres trabajador independiente o dependiente y tu ingreso anual es superior a 7 UIT S/ 30,100.00, deberás pagar impuesto a la renta.',
    )
    ruc = fields.Char(string='RUC')
    sistema_pension = fields.Selection(selection=SISTEMA_PENSION, string='Sistema de Pensión', groups="hr.group_hr_user")
    afp_asociado = fields.Selection(selection=AFP_PENSION, string='AFP',  groups="hr.group_hr_user")
    asignacion_familiar = fields.Boolean(string='Asignación Familiar')
    seguro_vida_ley = fields.Boolean(string='Seguro de Vida Ley')
    seguro_vida_ley_dsp = fields.Selection(selection=SEGUR_LEY,string='Seguro de Vida Ley')
    essalud = fields.Boolean(string='Essalud')
    eps = fields.Boolean(string='EPS')
    eps_dsp = fields.Selection(selection=EPS,string='EPS')
    sctr = fields.Boolean(string='SCTR')
    sctr_dsps = fields.Selection(selection=SCTR,string='SCTR')
    # confianza = fields.Boolean(string='Personal de Confianza')
    cargo_confianza = fields.Selection(
        selection=[
            ('direccion', 'Dirección'),
            ('confianza', 'Confianza'),
            ('nsfi', 'NSFI'),
            ('sfi', 'SFI'),
        ],
        string='Calificación',
    )

    bono_destaque = fields.Float(string='Bono Destaque S/.')
    sctr_pension = fields.Float(string='SCTR Pensión S/.')
    sctr_salud = fields.Float(string='SCTR Salud S/.')
    vida_ley = fields.Float(string='Seg.Vida Ley S/.')
    eps_monto = fields.Float(string='EPS S/.')

    #Equipos de Trabajo
    epp = fields.Boolean(string='EPP')
    epp_date = fields.Date(string='Fecha de Entrega')
    botas = fields.Boolean(string='Botas')
    botas_date = fields.Date(string='Fecha de Entrega')
    polo = fields.Boolean(string='Polo')
    polo_date = fields.Date(string='Fecha de Entrega')
    casco = fields.Boolean(string='Casco')
    casco_date = fields.Date(string='Fecha de Entrega')
    guantes = fields.Boolean(string='Guantes')
    guantes_date = fields.Date(string='Fecha de Entrega')
    lentes = fields.Boolean(string='Lentes')
    lentes_date = fields.Date(string='Fecha de Entrega')
    tapones_de_oido = fields.Boolean(string='Tapones de Oído')
    tapones_de_oido_date = fields.Date(string='Fecha de Entrega')
    polo_mc = fields.Boolean(string='Polo MC')
    polo_mc_date = fields.Date(string='Fecha de Entrega')
    polo_ml = fields.Boolean(string='Polo ML')
    polo_ml_date = fields.Date(string='Fecha de Entrega')
    pantalom = fields.Boolean(string='Pantalón')
    pantalom_date = fields.Date(string='Fecha de Entrega')
    zapatos = fields.Boolean(string='Zapatos (Punta de Acero)')
    zapatos_date = fields.Date(string='Fecha de Entrega')
    chaleco = fields.Boolean(string='Chaleco')
    chaleco_date = fields.Date(string='Fecha de Entrega')
    casaca = fields.Boolean(string='Casaca')
    casaca_date = fields.Date(string='Fecha de Entrega')

    #Nuevos Campos MOSEL
    regimen_laboral = fields.Selection(selection=REGIMEN_SELECTION, string='Régimen Laboral')
    fecha_acogimiento = fields.Date(string='Fec. Acogimiento')
    fecha_ingreso_spp = fields.Date(string='Fec.Ing.SPP.')
    carnet_essalud = fields.Char(string='Autogenerado')
    carnet_afp = fields.Char(string='Carnet AFP.')
    placa = fields.Char(string='Placa automovil o moto')
    cohabitante_ids = fields.Many2many(
        comodel_name='hr.family.info',
        string='Cohabitante',
    )
    tipo_vivienda = fields.Selection(selection=[
        ('propia', 'Propia'),
        ('alquilada', 'Alquilada'),
        ('familiares', 'Familiares'),
        ('pension', 'Pensión'),
        ('temporal', 'Temporal'),
    ], string='Tipo de Vivienda')
    emergency_contact2 = fields.Char(string='Contacto de emergencia 2')
    emergency_phone2 = fields.Char(string='Teléfono de emergencia 2')
    evaluacion_desempeno_ids = fields.One2many(
        comodel_name='evaluacion.desempeno',
        inverse_name='employee_id',
        string='Evaluación de desempeño',
    )

    departure_reason = fields.Selection(selection_add = [
        ('finish_test', 'Término de periodo de prueba'),
        ('finish_contract', 'Fin de contrato'),
        ('fired_mutuo', 'Mutuo disenso')])
    ade1qp = fields.Boolean(string='Ade 1Q(%)')
    ade1qp_monto = fields.Float(string='Porcentaje Ade 1Q(%)')
    ade1qm = fields.Boolean(string='Ade 1Q(S/.)')
    ade1qm_monto = fields.Float(string='Monto Ade 1Q(S/.)')


class HrDepartureWizard(models.TransientModel):
    _inherit = 'hr.departure.wizard'

    departure_reason = fields.Selection(selection_add = [
        ('finish_test', 'Término de periodo de prueba'),
        ('finish_contract', 'Fin de contrato'),
        ('fired_mutuo', 'Mutuo disenso')])


