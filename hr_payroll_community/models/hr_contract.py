# -*- coding:utf-8 -*-

import math

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError

MESES = {
    1: 'enero',
    2: 'febrero',
    3: 'marzo',
    4: 'abril',
    5: 'mayo',
    6: 'junio',
    7: 'julio',
    8: 'agosto',
    9: 'setiembre',
    10: 'octubre',
    11: 'noviembre',
    12: 'diciembre',
}


class HrContract(models.Model):
    _inherit = 'hr.contract'

    reingreso = fields.Boolean(string="Reingreso")

    def default_contrato_texto(self):
        domicilio_legal = ''
        if self.company_id.partner_id.street:
            domicilio_legal = self.company_id.street
        if self.company_id.partner_id.l10n_pe_district:
            if domicilio_legal:
                domicilio_legal = '{0} {1}'.format(domicilio_legal, self.company_id.partner_id.l10n_pe_district.name)
            else:
                domicilio_legal = self.company_id.partner_id.l10n_pe_district.name
        if self.company_id.partner_id.city_id:
            if domicilio_legal:
                domicilio_legal = '{0}, {1}'.format(domicilio_legal, self.company_id.partner_id.city_id.name)
            else:
                domicilio_legal = self.company_id.partner_id.city_id.name
        gerente_nombre = ''
        if self.company_id.representante_id:
            gerente_nombre = self.company_id.representante_id.name
        gerente_dni = ''
        if self.company_id.representante_id.vat:
            gerente_dni = self.company_id.representante_id.vat
        partida_electronica = ''
        if self.company_id.partida_electronica:
            partida_electronica = self.company_id.partida_electronica
        direccion_empleado = self.get_direccion()
        meses = 0
        if self.date_start and self.date_end:
            r = relativedelta(self.date_end, self.date_start)
            meses = r.months
            if r.days:
                meses += 1
        fch_inicio = ''
        if self.date_start:
            fch_inicio = '{0:02d} de {1} de {2}'.format(self.date_start.day, MESES[self.date_start.month], self.date_start.year)
        fch_fin = ''
        if self.date_end:
            fch_fin = '{0:02d} de {1} de {2}'.format(self.date_end.day, MESES[self.date_end.month], self.date_end.year)
        sueldo = ''
        if self.wage:
            suelo_texto = self.currency_id.amount_to_text(self.wage).replace('Soles', '')
            sueldo = '{0:,.2f} ({1} y 00/100 Soles)'.format(self.wage, suelo_texto)
        return '''
<center>
    <strong style="color: black;">CONTRATO DE TRABAJO A {14}</strong>
</center>
<br/>
Conste por el presente documento que se extiende por triplicado, el Contrato Individual de Trabajo de duración determinada de <strong style="color: black;">naturaleza temporal</strong>, originado por <strong style="color: black;">Necesidades de Mercado</strong>, que celebran, de conformidad con el Decreto Supremo N° 003-97-TR, de una parte la empresa {0}, con RUC Nº {1}, con domicilio legal en {2}, debidamente representado por su Gerente General Sr. {3}, identificado con DNI Nº {4}, según facultades que constan inscritas en la Partida Electrónica No {5} del Registro de Personas Jurídicas de Lima, a quien en adelante se le denominará <strong style="color: black;">LA EMPRESA</strong>, y de la otra parte <strong style="color: black;">{6}</strong> debidamente identificado con DNI No {7} de nacionalidad peruana, con domicilio en {8}; en adelante <strong style="color: black;">EL TRABAJADOR</strong>; en los términos y condiciones siguientes:
<br/><br/>
<strong style="color: black;">ANTECEDENTES:</strong>
<br/><br/>
<strong style="color: black;">LA EMPRESA</strong> es una persona jurídica de derecho privado, que se dedica al diseño de interiores y exteriores, actividades de arquitectura en general, elaboración de proyectos de obras de construcción y fabricación de muebles y carpintería en general.
<br/><br/>
Es el caso que, ante el imprevisible incremento en la demanda de los servicios  prestados por <strong style="color: black;">"LA EMPRESA"</strong>, debido al aumento temporal de actividades de nuestros principales clientes, debido a la orientación política y medidas gubernamentales que han generado una mayor inversión en grandes centros comerciales a nivel de Lima y provincias, se ha venido generando un aumento temporal en la actividad de <strong style="color: black;">"LA EMPRESA"</strong> por la mayor demanda de sus servicios,  motivo por el cual ésta última se ve en la necesidad de contratar personal idóneo por un tiempo determinado bajo la modalidad de naturaleza temporal por Necesidades de Mercado. En este orden de ideas, <strong style="color: black;">LA EMPRESA</strong> requiere cubrir el puesto de <strong style="color: black;">{9}</strong>.
<br/><br/>
En tal situación, se configura el supuesto previsto en el artículo 58° del D.S. N° 003-97-TR, Texto Único Ordenado del Decreto Legislativo N° 728 “Ley de Productividad y Competitividad Laboral” concordado con el artículo 76° del D.S. N° 001-96-TR, al estar originado el presente contrato en las Necesidades de Mercado de <strong style="color: black;">LA EMPRESA</strong>. Tal situación, corresponde a los contratos de naturaleza temporal, de acuerdo a lo dispuesto en el inciso b) del artículo 54° de la citada norma. 								
<br/><br/>
<strong style="color: black; text-decoration: underline;">PRIMERO:</strong> Por el presente documento <strong style="color: black;">LA EMPRESA</strong> contrata por duración determinada bajo la modalidad indicada, los servicios de <strong style="color: black;">EL TRABAJADOR</strong> para que cubra el puesto de <strong style="color: black;">{9}</strong> en razón de las causas objetivas precisadas en los antecedentes. 
<br/><br/>
En ese sentido, <strong style="color: black;">EL TRABAJADOR</strong> deberá realizar las labores inherentes al cargo, así como aquellas otras que estén o pudieran estar relacionadas, directa o indirectamente con el cargo a ser ocupado, pudiendo incluso, <strong style="color: black;">LA EMPRESA</strong>, disponer unilateralmente modificaciones en la prestación de los servicios de <strong style="color: black;">EL TRABAJADOR</strong> o el lugar en el que se prestan los mismos, siempre que éstas, sean razonables, se hagan en función a las necesidades y requerimientos de <strong style="color: black;">LA EMPRESA</strong> y de acuerdo con la capacidad y aptitudes de <strong style="color: black;">EL TRABAJADOR</strong>.
<br/><br/>
<strong style="color: black; text-decoration: underline;">SEGUNDO:</strong> <strong style="color: black;">EL TRABAJADOR</strong> se compromete a prestar la labor mencionada en la cláusula primera, ejecutando todo lo relacionado con dicho trabajo, y acatando el horario, reglamentos internos de trabajo, seguridad ocupacional, costumbres y directivas impartidas por <strong style="color: black;">LA EMPRESA</strong>.
<br/><br/>
<strong style="color: black;">EL TRABAJADOR</strong>, asimismo, declara que ha sido debidamente informado de la normativa interna sobre Seguridad y Salud en el trabajo y haber recibido la documentación relacionada a sus deberes y derechos, sobre dicha materia, tales como Reglamento y las recomendaciones de Seguridad y Salud en el Trabajo, las cuales se encuentran detalladas en el <strong style="color: black;">ANEXO 1</strong>.
<br/><br/>
<strong style="color: black; text-decoration: underline;">TERCERO:</strong> La vigencia del presente contrato es de {10} meses, renovable por acuerdo de partes. Empezará a regir a partir del día <strong style="color: black;">{11}</strong>, y vencerá de manera automática el día <strong style="color: black;">{12}</strong>, salvo que se pactará la renovación antes descrita.
<br/><br/>
<strong style="color: black; text-decoration: underline;">CUARTO:</strong> Conforme ha sido determinado por ambas partes, <strong style="color: black;">EL TRABAJADOR</strong> percibirá una remuneración mensual bruta de <strong style="color: black;">S/. {13}</strong>.
<br/><br/>
Esta suma le será entregada el último día de cada mes, debiendo firmar la boleta de pago correspondiente que acredita el pago realizado en señal de conformidad. Si el día de pago coincidiera con un día inhábil, la remuneración deberá ser cancelada el día hábil inmediatamente anterior. Dicha remuneración estará afecta a las retenciones por los impuestos y contribuciones de Ley.
<br/><br/>
Las ausencias injustificadas por parte de <strong style="color: black;">EL TRABAJADOR</strong> implican la pérdida de la remuneración proporcionalmente a la duración de dicha ausencia, sin perjuicio del ejercicio de las facultades disciplinarias propias de <strong style="color: black;">LA EMPRESA</strong> previstas en la legislación laboral y normas internas de <strong style="color: black;">LA EMPRESA</strong>.
<br/><br/>
<strong style="color: black; text-decoration: underline;">QUINTO:</strong> Queda entendido que <strong style="color: black;">LA EMPRESA</strong> no está obligada a dar aviso alguno adicional referente al término del presente contrato, operando su vencimiento en la fecha señalada en la cláusula tercera, oportunidad en la cual se abonará a <strong style="color: black;">EL TRABAJADOR</strong> los beneficios sociales que pudieran corresponderle. 
<br/><br/>
Se establece igualmente, que la suspensión del contrato de trabajo por alguna de las causas previstas en el artículo 12° del D.S. Nº 003-97-TR, no interrumpirá el plazo de duración del contrato.
<br/><br/>
<strong style="color: black; text-decoration: underline;">SEXTO:</strong> Se podrá resolver el contrato antes del vencimiento del plazo:
<br/><br/>
1.	De común acuerdo entre las partes;
<br/>
2.	Por las causales de extinción previstas en el artículo 16° del D.S. N° 003-97-TR;
<br/>
3.	Por decisión unilateral de cualquiera de las partes de acuerdo a las normas legales vigentes;
<br/>
4.	Por las causas justas de despido relacionadas con la capacidad y conducta del trabajador previstas en los artículos 23° y 24° del D.S. N° 003-97-TR; y, 
<br/>
5.	Por reducción o liquidación total de personal de acuerdo a los procedimientos establecidos por las normas laborales vigentes.
<br/><br/>
<strong style="color: black; text-decoration: underline;">SÉPTIMO:</strong> <strong style="color: black;">EL TRABAJADOR</strong> conviene en observar y mantener de manera confidencial, toda la información obtenida por cualquier medio o fuente que estuviera relacionada de cualquier forma con el objeto social y actividades de <strong style="color: black;">LA EMPRESA</strong>, sus trabajadores, sus clientes, proveedores, productos, servicios, tecnología de la información, cualquier otra entidad con la que <strong style="color: black;">LA EMPRESA</strong> tuviera relación comercial o jurídica, en adelante <strong style="color: black;">LA INFORMACIÓN CONFIDENCIAL</strong>, sin limitación alguna.
<br/><br/>
Las obligaciones de confidencialidad contenidas en la presente cláusula, subsistirán indefinidamente aún después de concluido el vinculo laboral.
<br/><br/>
En el supuesto que <strong style="color: black;">EL TRABAJADOR</strong> no cumpliera con lo dispuesto en esta cláusula, incurrirá en falta grave laboral y se aplicará las sanciones disciplinarias más drásticas que regule el Reglamento Interno o en su defecto la legislación laboral, sin perjuicio de la exigibilidad de los daños y perjuicios que pudieran haberse irrogado. De incurrir en incumplimiento, luego de concluida la relación laboral, será pasible de las demandas por daños y perjuicios que correspondan.
<br/><br/>
<strong style="color: black;">EL TRABAJADOR</strong> deberá tener en cuenta, principalmente, lo siguiente: 
<br/><br/>
a)	Observar ante cualquier persona, entidad o empresa una discreción absoluta sobre cualquier actividad o información referida a <strong style="color: black;">LA EMPRESA</strong> y/o sus representantes; a las que hubiera tenido acceso con motivo de la prestación de sus servicios.
<br/>
b)	No revelar a ninguna persona, entidad o empresa, ni usar para ningún propósito, en provecho propio o de terceros, cualquier información vinculada a <strong style="color: black;">LA EMPRESA</strong>. 
<br/>
c)	No revelar ningún tipo de información confidencial o de propiedad de <strong style="color: black;">LA EMPRESA</strong> a trabajadores de ésta, salvo que dicha persona necesite conocer tal información por razón de sus funciones. Si hubiese cualquier duda sobre lo que constituye información confidencial o sobre si la información debe ser revelada y a quién, <strong style="color: black;">EL TRABAJADOR</strong> se obliga a solicitar autorización de sus superiores.
<br/>
d)	Devolver a <strong style="color: black;">LA EMPRESA</strong>, al extinguirse la relación laboral, sea cual fuere la causa, cualquier documento que contenga o revele información que sea confidencial o de propiedad de aquella.
<br/><br/>
Las obligaciones establecidas en la presente cláusula serán exigibles durante la vigencia de la relación laboral, así como luego de extinguida ésta. 
<br/><br/>
<strong style="color: black; text-decoration: underline;">OCTAVO:</strong> <strong style="color: black;">EL TRABAJADOR</strong>, se compromete y obliga a que toda la información, trabajo o investigación obtenida, incluyendo invenciones, softwares, diagramas y otros, originados y/o generados por su trabajo durante las vigencias de su relación laboral, es de propiedad exclusiva de <strong style="color: black;">LA EMPRESA</strong>; inclusive, los borradores y trabajos preliminares de éstos y que, en consecuencia, reconoce y acepta que se trata de información auditable por <strong style="color: black;">LA EMPRESA</strong>. 
Por tanto, <strong style="color: black;">EL TRABAJADOR</strong> cede a <strong style="color: black;">LA EMPRESA</strong>, sin costo alguno cualquier derecho de propiedad intelectual que pudiera corresponderle sobre toda la información, trabajo o investigación mencionado en la presente cláusula.  
<br/><br/>
<strong style="color: black; text-decoration: underline;">NOVENO:</strong> <strong style="color: black;">EL TRABAJADOR</strong> se obliga a no asumir la condición de accionista, socio, inversionista, fundador, ejecutivo, director, gerente, funcionario, apoderado, asesor, empleado, asistente, servidor y/o trabajador, en forma directa y/o indirecta, de cualquier otra persona natural y/o jurídica ubicada en el territorio de la República Peruana y/o en el extranjero y que se encuentre dedicada al objeto social de <strong style="color: black;">LA EMPRESA</strong>. De igual modo se obliga a efectuar la prestación de sus servicios de forma exclusiva para <strong style="color: black;">LA EMPRESA</strong>.
<br/><br/>
La obligación contenida en la presente cláusula, subsistirá aún después de concluido el vinculo laboral, hasta un máximo de dos años de extinguido el mismo. <strong style="color: black;">EL TRABAJADOR</strong> queda prohibido de convocar a personal de <strong style="color: black;">LA EMPRESA</strong> para ocupar cargos en compañías distintas a ésta, siendo responsable por los daños y perjuicios que el incumplimiento de estas obligaciones pueda generarle a <strong style="color: black;">LA EMPRESA</strong>.
<br/><br/>
<strong style="color: black; text-decoration: underline;">DÉCIMO:</strong> DE LA JORNADA DE TRABAJO.
Se acuerda una jornada de trabajo de 48 horas semanales y/u ocho (08) horas diarias, pudiendo <strong style="color: black;">LA EMPRESA</strong> establecer días de descanso en otro día de la semana. <strong style="color: black;">EL TRABAJADOR</strong> cumplirá con el horario de ingreso y salida vigente en <strong style="color: black;">LA EMPRESA</strong>. De Lunes a Viernes de 8:30 am a 6:00 pm que incluye 60 minutos de refrigerio, y los días sábados de 9:00 am a 1:00 pm. 
<br/><br/>
Queda expresamente pactado y así aceptado por <strong style="color: black;">EL TRABAJADOR</strong> que excepcionalmente y por necesidad de mercado <strong style="color: black;">LA EMPRESA</strong> puede decidir no hacer uso de la jornada máxima legal sin que ello justifique reducción, ni ampliación de remuneraciones en caso corresponda.
<br/><br/>
<strong style="color: black;">LA EMPRESA</strong> podrá en mérito de las facultades establecidas por el Artículo 2º del D.S. 007-2002-TR (Texto Único Ordenado del  Decreto Legislativo Nº 854, Ley de Jornada de Trabajo, Horario y Trabajo en Sobretiempo modificado por Ley N°  27671) establecer jornadas compensatorias de trabajo, de tal forma que en algunos días la jornada ordinaria sea mayor y en otras menor de 8 horas, así como reducir o ampliar el número de días de la jornada semanal de trabajo, pudiendo prorratear las horas dentro de los restantes días de la semana. 
<br/><br/>
<strong style="color: black; text-decoration: underline;">DÉCIMO PRIMERO:</strong> En caso <strong style="color: black;">EL TRABAJADOR</strong> decida poner término a su vínculo laboral por renuncia o retiro voluntario, deberá dar aviso por escrito a <strong style="color: black;">LA EMPRESA</strong> con un plazo no menor a treinta (30) días naturales de anticipación, de conformidad con lo establecido en el artículo 18° del D.S. Nº 003-97-TR. Si <strong style="color: black;">EL TRABAJADOR</strong> omitiese el cumplimiento de este preaviso, y como consecuencia de ello no cumpliera con prestar sus servicios dentro de los treinta (30) días siguientes a la presentación de su renuncia, la Gerencia General se encontrara facultada de iniciar el procedimiento de despido por causal de falta grave, imputable como abandono de trabajo, y, asimismo, en función al perjuicio económico que ocasione, podrá demandar al trabajador una indemnización por los daños y perjuicios a que se refiere el artículo 51° del D.S. N° 001-97-TR.
<br/><br/>
Sin afectar las consecuencias del despido por causal antes indicado, <strong style="color: black;">EL TRABAJADOR</strong> deberá pagar una penalidad a favor de <strong style="color: black;">LA EMPRESA</strong>; cuyo monto será equivalente al doble de los días dejados de laborar. A estos efectos, el valor día es equivalente a un treintavo de la remuneración mensual. En los casos en que la remuneración sea variable, el valor día será equivalente al promedio de las últimas seis remuneraciones mensuales.
<br/><br/>
La referida penalidad podrá ser compensada de la liquidación que le corresponda percibir a <strong style="color: black;">EL TRABAJADOR</strong> a su cese, para lo cual éste, a través del presente acto, otorga su consentimiento expreso a <strong style="color: black;">LA EMPRESA</strong> para proceder de esa manera. La penalidad establecida en el presente artículo será aplicable también en caso el vínculo laboral se extinga por decisión de <strong style="color: black;">LA EMPRESA</strong> al producirse intencionalmente el abandono del centro de trabajo por parte de <strong style="color: black;">EL TRABAJADOR</strong>, por ausencias injustificadas, según ley. 
<br/><br/>
<strong style="color: black; text-decoration: underline;">DECIMO SEGUNDO:</strong> Queda claramente establecido que <strong style="color: black;">LA EMPRESA</strong> podrá usar total o parcialmente las filmaciones y material visual, auditivo y/o audiovisual con la imagen y/o grabaciones de la voz de <strong style="color: black;">EL TRABAJADOR</strong>, que pudieran existir producto de la relación laboral, quien -para tal efecto- otorga su consentimiento expreso e irrevocable para su difusión, en el territorio peruano o el extranjero, a través de cualquier medio y por plazo indefinido, aún una vez culminado el vínculo laboral, sin que ello signifique el pago de retribución alguna. Consecuentemente, <strong style="color: black;">EL TRABAJADOR</strong> cede en forma expresa, incondicionada, irrestricta e irrevocable a favor de <strong style="color: black;">LA EMPRESA</strong> sus derechos de voz y/o imagen prestados dentro de la relación laboral.
<br/><br/>
<strong style="color: black; text-decoration: underline;">DÉCIMO TERCERO:</strong> <strong style="color: black;">EL TRABAJADOR</strong> estará sujeto a un período de prueba los que se computan desde el día de inicio de las labores hasta el término de este. Queda entendido que durante este período de prueba <strong style="color: black;">LA EMPRESA</strong> podrá resolver el contrato sin expresión de causa.
<br/><br/>
<strong style="color: black; text-decoration: underline;">DÉCIMO CUARTO:</strong> El presente contrato se rige por la legislación laboral de la actividad privada de conformidad con lo dispuesto por el artículo 53 ° y siguiente del D.S. N° 003-97-TR, relativo a contratos de trabajos sujetos a modalidad. Las partes acuerdan poner en conocimiento del Ministerio de Trabajo el presente contrato de acuerdo con las normas laborales vigentes.
<br/><br/>
<strong style="color: black; text-decoration: underline;">DECIMO QUINTO:</strong> En cumplimiento con la Ley N° 29733 y su Reglamento, se le comunica <strong style="color: black;">EL TRABAJADOR</strong> que sus datos personales y/o sensibles, obtenidos en virtud de la relación laboral, han sido incorporados en el Banco de Datos de Trabajadores de <strong style="color: black;">LA EMPRESA</strong>, el mismo que se conserva de forma confidencial, cumpliendo con las medidas de seguridad requeridas por la norma de la materia.
<br/><br/>
En este sentido, <strong style="color: black;">EL TRABAJADOR</strong> brinda su consentimiento informado, previo, libre, expreso e inequívoco para que <strong style="color: black;">LA EMPRESA</strong> pueda conservar y tratar dichos datos con los siguientes fines: (i) dar cumplimiento a las obligaciones previstas por ley; (ii) efectuar el pago de salarios, prestaciones sociales, indemnizaciones y aportes a la seguridad social y los procesos operativos inherentes a ello; (iii) afiliar a <strong style="color: black;">EL TRABAJADOR</strong> y a su familia a las entidades que forman parte de su plan de compensación; (iv) proporcionar información que pueda ser de interés del <strong style="color: black;">EL TRABAJADOR</strong> y/o aquella información  que deba ser proporcionada por <strong style="color: black;">LA EMPRESA</strong> a consecuencia de un mandato judicial o legal; (v) actividades requeridas para desarrollar el objeto social de <strong style="color: black;">LA EMPRESA</strong>.
<br/><br/>
A estos efectos, <strong style="color: black;">LA EMPRESA</strong>, podrá transferir, dentro y/o fuera del territorio nacional, según corresponda, los datos  de <strong style="color: black;">EL TRABAJADOR</strong> necesarios para  sus empresas vinculadas ubicadas en Perú  y/o con las empresas sucursales, filiales y/o subsidiarias de <strong style="color: black;">LA EMPRESA</strong> ubicadas en Perú o las que se pueda constituir en el extranjero, así como a aquellas empresas con las que mantenga relaciones comerciales, incluidos centrales de riesgo, entidades financieras, proveedores, y/o autoridades públicas competentes en el desarrollo de su objeto social, quienes deberán adoptar las medidas de seguridad establecidas en las normas sobre la materia. 
<br/><br/>
<strong style="color: black;">EL TRABAJADOR</strong> declara conocer sus derechos de acceso, rectificación, cancelación y oposición, que podrá ejercer, si así lo desea, ante el titular y/o responsable del Banco de Datos, en el domicilio indicado en la introducción del presente documento. Para ello <strong style="color: black;">LA EMPRESA</strong> pondrá a disposición de <strong style="color: black;">EL TRABAJADOR</strong> los canales de información y mecanismos para proceder con la revocatoria, rectificación, cancelación y oposición de los datos personales. 
<br/><br/>
En el supuesto de extinción de la relación laboral, los datos personales se mantendrán, en la Base de Datos de Trabajadores y/o derivarlos al Banco de Datos de Ex Trabajadores, mientras se consideren necesarios para el cumplimiento de las obligaciones laborales previstas por el Decreto
<br/><br/>
<strong style="color: black; text-decoration: underline;">DÉCIMO SEXTO:</strong> En el improbable caso de que lleguen a existir discrepancias entre las partes sobre los alcances o interpretación del presente contrato, los contratantes se comprometen a poner el mejor de sus esfuerzos con el fin de lograr una solución armoniosa a sus diferencias.
<br/><br/>
De no resultar eso posible, las partes se obligan a someter todas sus diferencias que se deriven o no se deriven del presente contrato, aun arbitraje de derecho conforme a la Sexta Disposición Complementaria de la Ley Procesal del Trabajo, Ley No 29497, y normas complementarias, a cargo de tres árbitros, uno nombrado por cada una de las partes y el tercero designado por los dos últimos quien lo presidirá. Cada parte asumirá los honorarios de cada árbitro y los del presidente serán asumidos en partes iguales.
<br/><br/>
En caso el arbitraje no sea posible, las partes contratantes renuncian al fuero de sus domicilios y se someten exclusivamente a la jurisdicción de los jueces y Tribunales de Lima, en todo lo relacionado con el cumplimiento del contrato.
<br/><br/>
Ambas partes, señalan como domicilio legal el indicado en el presente documento. Cualquier cambio de domicilio, por parte de <strong style="color: black;">EL TRABAJADOR</strong>, deberá ser notificado a la otra parte de forma escrita con diez (10) días de anticipación. 
<br/><br/>
<center>
    <span>Hecho en tres ejemplares de un mismo tenor y para un sólo efecto que se firman en Lima, el día {11}.</span>
</center>
    '''.format(
            self.company_id.name,
            self.company_id.vat,
            domicilio_legal,
            gerente_nombre,
            gerente_dni,
            partida_electronica,
            self.employee_id.name,
            self.employee_id.identification_id,
            direccion_empleado,
            self.employee_id.job_title,
            meses,
            fch_inicio,
            fch_fin,
            sueldo,
            self.type_id.name,
        )

    @api.depends('wage')
    def _calcula_hora_dias(self):
        for contract in self:
            if contract.wage:
                sueldo = contract.wage
                if self.env['ir.config_parameter'].sudo().get_param('incluir_af'):
                    if contract.employee_id.asignacion_familiar:
                        asignacion_familiar = float(
                            self.env['ir.config_parameter'].sudo().get_param('asignacion_familiar', default=0.0)
                        )
                        sueldo += asignacion_familiar
                contract.over_day = self.my_round(sueldo / 30, 2)
                contract.over_hour = self.my_round((sueldo / 30) / 8, 2)

    struct_id = fields.Many2one('hr.payroll.structure', string='Salary Structure')
    schedule_pay = fields.Selection([
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('semi-annually', 'Semi-annually'),
        ('annually', 'Annually'),
        ('weekly', 'Weekly'),
        ('bi-weekly', 'Bi-weekly'),
        ('bi-monthly', 'Bi-monthly'),
    ], string='Scheduled Pay', index=True, default='monthly',
        help="Defines the frequency of the wage payment.")
    resource_calendar_id = fields.Many2one(required=True, help="Employee's working schedule.")
    hra = fields.Monetary(string='Subsidio por Alquiler de Casa', tracking=True, help="House rent allowance.")
    travel_allowance = fields.Monetary(string="Gastos de Viaje", help="Travel allowance")
    da = fields.Monetary(string="Subsidio por Escasez en Canasta Familiar", help="Dearness allowance")
    meal_allowance = fields.Monetary(string="Asignación de Alimentos", help="Meal allowance")
    medical_allowance = fields.Monetary(string="Subsidio Médico", help="Medical allowance")
    other_allowance = fields.Monetary(string="Otro Subsidio", help="Other allowances")
    # periodo_vacacional_ids = fields.One2many(
    #     comodel_name='hr.periodo.vacacional',
    #     string='Periodos vacacionales',
    #     inverse_name='contract_id',
    # )
    sueldo_ids = fields.One2many(
        comodel_name='hr.sueldo.historico',
        string='Sueldo histórico',
        inverse_name='contract_id',
    )
    wage = fields.Monetary(required=False)
    cts_ids = fields.One2many(
        comodel_name='cts',
        inverse_name='contract_id',
        string='CTS',
    )
    over_hour = fields.Monetary(
        string='Pago por hora',
        compute="_calcula_hora_dias",
        store=True,
    )
    over_day = fields.Monetary(
        string='Pago Diario',
        compute="_calcula_hora_dias",
        store=True,
    )
    contrato_texto = fields.Html(
        string='Contrato',
        default=default_contrato_texto,
    )
    contrato_texto_validado = fields.Boolean(string='Validado')

    def my_round(self, n, ndigits):
        part = n * 10 ** ndigits
        delta = part - int(part)
        if delta >= 0.5 or -0.5 < delta <= 0:
            part = math.ceil(part)
        else:
            part = math.floor(part)
        return part / (10 ** ndigits)

    def get_all_structures(self):
        structures = self.mapped('struct_id')
        if not structures:
            return []
        return list(set(structures._get_parent_structure().ids))

    def get_attribute(self, code, attribute):
        return self.env['hr.contract.advantage.template'].search([('code', '=', code)], limit=1)[attribute]

    def set_attribute_value(self, code, active):
        for contract in self:
            if active:
                value = self.env['hr.contract.advantage.template'].search([('code', '=', code)], limit=1).default_value
                contract[code] = value
            else:
                contract[code] = 0.0

    def cambio_sueldo_open_action(self):
        return {
            'name': 'Cambio sueldo',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'cambio.sueldo.wizard',
            'view_id': False,
            'context': {
                'contract': self.id,
                'currency': self.currency_id.id,
            },
            'type': 'ir.actions.act_window',
            'target': 'new',
        }

    def _cron_actualizar_costo_horas_extra(self):
        self.search([])._calcula_hora_dias()

    def descargar_contrato(self):
        if not self.contrato_texto_validado:
            raise UserError('Validar el contrato antes de imprimirlo.')
        return self.env.ref('hr_payroll_community.contrato_report_action').report_action(self)

    def validar_contrato(self):
        self.contrato_texto_validado = True

    def restablecer_contrato(self):
        self.contrato_texto = self.default_contrato_texto()

    def get_direccion(self):
        return ''

class HrContractAdvandageTemplate(models.Model):
    _name = 'hr.contract.advantage.template'
    _description = "Employee's Advantage on Contract"

    name = fields.Char('Name', required=True)
    code = fields.Char('Code', required=True)
    lower_bound = fields.Float('Lower Bound', help="Lower bound authorized by the employer for this advantage")
    upper_bound = fields.Float('Upper Bound', help="Upper bound authorized by the employer for this advantage")
    default_value = fields.Float('Default value for this advantage')
