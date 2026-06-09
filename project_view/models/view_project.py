from odoo import models, fields, api, tools
from odoo.exceptions import RedirectWarning, UserError

class ProjectProjectView(models.Model):
    _name = 'project.project.view'
    _auto = False

    name = fields.Char('Nombre del Proyecto')
    partner_id = fields.Char('Cliente')
    analytic_account_id = fields.Char('Cuenta Analítica')
    moneda = fields.Char('Moneda')
    """Reporte"""
    prj_date_start = fields.Date('FECHA INICIO:')
    prj_date = fields.Date('FECHA FIN:')
    prj_presupuesto = fields.Float('COTIZACIÓN AL CLIENTE:')
    prj_margen_esperada = fields.Float('RENTABILIDAD ESPERADA %:')
    prj_utilidad_esperada = fields.Float('UTILIDAD ESPERADA :')
    prj_costo_esperado_proyectados = fields.Float('COSTOS ESPERADOS O PROYECTADOS % : ')
    prj_ppto_costo_base = fields.Float('PPTO COSTO BASE : ')
    ids_project_line0 = fields.One2many('project.line0.view', 'ids_project')
    ids_project_line1 = fields.One2many('project.line1.view', 'ids_project')
    ids_project_line2 = fields.One2many('project.line2.view', 'ids_project')
    #x_ids_materiales = fields.One2many('stock.move', 'analytic_account_id','Materiales')


    def init(self):
        """ Event Question main report """
        print('*************** ENTRO **********************')
        tools.drop_view_if_exists(self._cr, 'project_project_view')
        self._cr.execute(""" CREATE VIEW project_project_view AS (

                select 
                p.id,
                p.name, 
                c.name partner_id,
                a.name analytic_account_id,
                m.name moneda,
                p.date_start prj_date_start,
                p.date prj_date,
                p.prj_presupuesto,
                ((1 - (case when l.prj_costo_esperado_proyectados is null then 0 else l.prj_costo_esperado_proyectados end)) * 100) prj_margen_esperada,
                (p.prj_presupuesto * (1 - (case when l.prj_costo_esperado_proyectados is null then 0 else l.prj_costo_esperado_proyectados end)))prj_utilidad_esperada,
               (case when l.prj_costo_esperado_proyectados is null then 0 else l.prj_costo_esperado_proyectados end) * 100 prj_costo_esperado_proyectados,
                (p.prj_presupuesto - ((p.prj_presupuesto * (1 - (case when l.prj_costo_esperado_proyectados is null then 0 else l.prj_costo_esperado_proyectados end)))))prj_ppto_costo_base                
                from project_project p 
                left join res_partner c on c.id = p.partner_id
                inner join account_analytic_account a on a.id=p.analytic_account_id
                inner join res_currency m on m.id = p.moneda
                left join (select l.ids_project, sum(l.presupuesto - (l.presupuesto*(l.margen_esperado/100)))/sum(l.presupuesto + l.presupuesto_adicional) prj_costo_esperado_proyectados from project_line l group by  l.ids_project)l on  p.id = l.ids_project

        )""")

class project_line_View(models.Model):
    _name = 'project.line0.view'
    _auto = False

    _description = 'Detalle proyecto'
    """One2Many"""
    ids_project = fields.Many2one('project.project.view')
    """Details"""
    partida = fields.Char('cod.Part.')
    partida_name = fields.Char('Partida')

    """Reporte-Ingresos"""
    presupuesto = fields.Float('Presupuesto')
    presupuesto_adicional = fields.Float('Ppto Adicional')
    total_ppto  = fields.Float('Total Ppto')
    margen_esperado  = fields.Float('Margen por Partida esperado %')
    ppto_costo_base  = fields.Float('Ppto Costo Base')
    costo_adicional_reproceso  = fields.Float('Costo Ppto adic. Por reprocesos')

    """Reporte-Costos"""
    costo_acumulado_regular  = fields.Float('Costos Acumulados ')
    costo_acumulado_adicional  = fields.Float('Costos Adicionales')
    costo_acumulado_reproceso  = fields.Float('Costo de Reprocesos')
    total_costos_ejecutados  = fields.Float('Total Costos Ejecutados')
    costo_proyectado_ejecutado  = fields.Float('Costos proy vs ejecutados')
    
    """Reporte-Utilidad"""
    utilidad_por_partida  = fields.Float('Utilidad por partida' )
    margen_ejecutado  = fields.Float('Margen ejecutado')
    margen_proy_ejecutado  = fields.Float('Margen proy vs ejecutado' )


    def init(self):
        tools.drop_view_if_exists(self._cr, 'project_line0_view')
        self._cr.execute(""" CREATE VIEW project_line0_view AS (
              select 
                        o.id,
                        o.ids_project,
                        o.partida,
                        o.partida_name,
                        o.presupuesto,
                        o.presupuesto_adicional,
                        o.total_ppto,
                        o.margen_esperado,
                        o.ppto_costo_base,
                        o.costo_adicional_reproceso,
                        o.costo_acumulado_regular,
                        o.costo_acumulado_adicional,
                        o.costo_acumulado_reproceso,
                        (o.costo_acumulado_regular + o.costo_acumulado_adicional + o.costo_acumulado_reproceso) total_costos_ejecutados,
                        (o.ppto_costo_base - (o.costo_acumulado_regular + o.costo_acumulado_adicional + o.costo_acumulado_reproceso))costo_proyectado_ejecutado,
                        (o.total_ppto - (o.costo_acumulado_regular + o.costo_acumulado_adicional + o.costo_acumulado_reproceso))utilidad_por_partida,
                        ((o.total_ppto - (o.costo_acumulado_regular + o.costo_acumulado_adicional + o.costo_acumulado_reproceso)) / o.presupuesto) *100  margen_ejecutado,
                        (o.margen_esperado) - (((o.total_ppto - (o.costo_acumulado_regular + o.costo_acumulado_adicional + o.costo_acumulado_reproceso)) / o.presupuesto) *100)  margen_proy_ejecutado
                        from (select 
                        l.id,
                        l.ids_project,
                        p.code partida,
                        p.name partida_name,
                        l.presupuesto,	
                        l.presupuesto_adicional,	
                        (l.presupuesto + l.presupuesto_adicional) total_ppto,	
                        l.margen_esperado,	
                        (l.presupuesto - (l.presupuesto*(l.margen_esperado/100)))ppto_costo_base,	
                        case when ((l.presupuesto_adicional) - (l.presupuesto_adicional * (l.presupuesto - (l.presupuesto*(l.margen_esperado/100)))))>0 then ((l.presupuesto_adicional) - (l.presupuesto_adicional * (l.presupuesto - (l.presupuesto*(l.margen_esperado/100))))) else 0 end costo_adicional_reproceso,
                        case when pr.costo_acumulado_regular is null then 0 else pr.costo_acumulado_regular end costo_acumulado_regular,	
                        case when pa.costo_acumulado_adicional is null then 0 else pa.costo_acumulado_adicional end costo_acumulado_adicional,
                        case when pp.costo_acumulado_reproceso is null then 0 else pp.costo_acumulado_reproceso end costo_acumulado_reproceso
                        from project_line l
                        inner join account_budget_post p on p.id= l.partida
                        left join (select account_analytic_id,sub_partida,sum(precio_total_soles) costo_acumulado_regular  from purchase_order_line  where state in ('purchase','done') and tipo_gasto='regular' group by account_analytic_id,sub_partida) pr
                                    on pr.account_analytic_id = l.account_analytic_id  and pr.sub_partida = l.partida
                        left join (select account_analytic_id,sub_partida,sum(precio_total_soles) costo_acumulado_adicional  from purchase_order_line  where state in ('purchase','done') and tipo_gasto='adicional' group by account_analytic_id,sub_partida) pa
                                    on pa.account_analytic_id = l.account_analytic_id  and pa.sub_partida = l.partida
                        left join (select account_analytic_id,sub_partida,sum(precio_total_soles) costo_acumulado_reproceso  from purchase_order_line  where state in ('purchase','done') and tipo_gasto='reproceso' group by account_analytic_id,sub_partida) pp
                                    on pp.account_analytic_id = l.account_analytic_id  and pp.sub_partida = l.partida
                        ) o



        )""")


class project_line_View(models.Model):
    _name = 'project.line1.view'
    _auto = False

    _description = 'Detalle proyecto'
    """One2Many"""
    ids_project = fields.Many2one('project.project.view')
    """Details"""
    partida = fields.Char('cod.Part.')
    partida_name = fields.Char('Partida')

    """Reporte-Ingresos"""
    presupuesto = fields.Float('Presupuesto')
    presupuesto_adicional = fields.Float('Ppto Adicional')
    total_ppto  = fields.Float('Total Ppto')
    margen_esperado  = fields.Float('Margen por Partida esperado %')
    ppto_costo_base  = fields.Float('Ppto Costo Base')
    costo_adicional_reproceso  = fields.Float('Costo Ppto adic. Por reprocesos')

    """Reporte-Costos"""
    costo_acumulado_regular  = fields.Float('Costos Acumulados ')
    costo_acumulado_adicional  = fields.Float('Costos Adicionales')
    costo_acumulado_reproceso  = fields.Float('Costo de Reprocesos')
    total_costos_ejecutados  = fields.Float('Total Costos Ejecutados')
    costo_proyectado_ejecutado  = fields.Float('Costos proy vs ejecutados')
    
    """Reporte-Utilidad"""
    utilidad_por_partida  = fields.Float('Utilidad por partida' )
    margen_ejecutado  = fields.Float('Margen ejecutado')
    margen_proy_ejecutado  = fields.Float('Margen proy vs ejecutado' )


    def init(self):
        tools.drop_view_if_exists(self._cr, 'project_line1_view')
        self._cr.execute(""" CREATE VIEW project_line1_view AS (
              select 
                        o.id,
                        o.ids_project,
                        o.partida,
                        o.partida_name,
                        o.presupuesto,
                        o.presupuesto_adicional,
                        o.total_ppto,
                        o.margen_esperado,
                        o.ppto_costo_base,
                        o.costo_adicional_reproceso,
                        o.costo_acumulado_regular,
                        o.costo_acumulado_adicional,
                        o.costo_acumulado_reproceso,
                        (o.costo_acumulado_regular + o.costo_acumulado_adicional + o.costo_acumulado_reproceso) total_costos_ejecutados,
                        (o.ppto_costo_base - (o.costo_acumulado_regular + o.costo_acumulado_adicional + o.costo_acumulado_reproceso))costo_proyectado_ejecutado,
                        (o.total_ppto - (o.costo_acumulado_regular + o.costo_acumulado_adicional + o.costo_acumulado_reproceso))utilidad_por_partida,
                        ((o.total_ppto - (o.costo_acumulado_regular + o.costo_acumulado_adicional + o.costo_acumulado_reproceso)) / o.presupuesto) *100  margen_ejecutado,
                        (o.margen_esperado) - (((o.total_ppto - (o.costo_acumulado_regular + o.costo_acumulado_adicional + o.costo_acumulado_reproceso)) / o.presupuesto) *100)  margen_proy_ejecutado
                        from (select 
                        l.id,
                        l.ids_project,
                        p.code partida,
                        p.name partida_name,
                        l.presupuesto,	
                        l.presupuesto_adicional,	
                        (l.presupuesto + l.presupuesto_adicional) total_ppto,	
                        l.margen_esperado,	
                        (l.presupuesto - (l.presupuesto*(l.margen_esperado/100)))ppto_costo_base,	
                        case when ((l.presupuesto_adicional) - (l.presupuesto_adicional * (l.presupuesto - (l.presupuesto*(l.margen_esperado/100)))))>0 then ((l.presupuesto_adicional) - (l.presupuesto_adicional * (l.presupuesto - (l.presupuesto*(l.margen_esperado/100))))) else 0 end costo_adicional_reproceso,
                        case when pr.costo_acumulado_regular is null then 0 else pr.costo_acumulado_regular end costo_acumulado_regular,	
                        case when pa.costo_acumulado_adicional is null then 0 else pa.costo_acumulado_adicional end costo_acumulado_adicional,
                        case when pp.costo_acumulado_reproceso is null then 0 else pp.costo_acumulado_reproceso  end costo_acumulado_reproceso
                        from project_line l
                        inner join account_budget_post p on p.id= l.partida
                        left join (select account_analytic_id,sub_partida,sum(precio_total_soles) costo_acumulado_regular  from purchase_order_line  where state in ('purchase','done') and tipo_gasto='regular' group by account_analytic_id,sub_partida) pr
                                    on pr.account_analytic_id = l.account_analytic_id  and pr.sub_partida = l.partida
                        left join (select account_analytic_id,sub_partida,sum(precio_total_soles) costo_acumulado_adicional  from purchase_order_line  where state in ('purchase','done') and tipo_gasto='adicional' group by account_analytic_id,sub_partida) pa
                                    on pa.account_analytic_id = l.account_analytic_id  and pa.sub_partida = l.partida
                        left join (select account_analytic_id,sub_partida,sum(precio_total_soles) costo_acumulado_reproceso  from purchase_order_line  where state in ('purchase','done') and tipo_gasto='reproceso' group by account_analytic_id,sub_partida) pp
                                    on pp.account_analytic_id = l.account_analytic_id  and pp.sub_partida = l.partida
                        ) o


        )""")

class project_line_View(models.Model):
    _name = 'project.line2.view'
    _auto = False

    _description = 'Detalle proyecto'
    """One2Many"""
    ids_project = fields.Many2one('project.project.view')
    """Details"""
    partida = fields.Char('cod.Part.')
    partida_name = fields.Char('Partida')

    """Reporte-Ingresos"""
    presupuesto = fields.Float('Presupuesto')
    presupuesto_adicional = fields.Float('Ppto Adicional')
    total_ppto  = fields.Float('Total Ppto')
    margen_esperado  = fields.Float('Margen por Partida esperado %')
    ppto_costo_base  = fields.Float('Ppto Costo Base')
    costo_adicional_reproceso  = fields.Float('Costo Ppto adic. Por reprocesos')

    """Reporte-Costos"""
    costo_acumulado_regular  = fields.Float('Costos Acumulados ')
    costo_acumulado_adicional  = fields.Float('Costos Adicionales')
    costo_acumulado_reproceso  = fields.Float('Costo de Reprocesos')
    total_costos_ejecutados  = fields.Float('Total Costos Ejecutados')
    costo_proyectado_ejecutado  = fields.Float('Costos proy vs ejecutados')
    
    """Reporte-Utilidad"""
    utilidad_por_partida  = fields.Float('Utilidad por partida' )
    margen_ejecutado  = fields.Float('Margen ejecutado')
    margen_proy_ejecutado  = fields.Float('Margen proy vs ejecutado' )


    def init(self):
        tools.drop_view_if_exists(self._cr, 'project_line2_view')
        self._cr.execute(""" CREATE VIEW project_line2_view AS (
               select 
                        o.id,
                        o.ids_project,
                        o.partida,
                        o.partida_name,
                        o.presupuesto,
                        o.presupuesto_adicional,
                        o.total_ppto,
                        o.margen_esperado,
                        o.ppto_costo_base,
                        o.costo_adicional_reproceso,
                        o.costo_acumulado_regular,
                        o.costo_acumulado_adicional,
                        o.costo_acumulado_reproceso,
                        (o.costo_acumulado_regular + o.costo_acumulado_adicional + o.costo_acumulado_reproceso) total_costos_ejecutados,
                        (o.ppto_costo_base - (o.costo_acumulado_regular + o.costo_acumulado_adicional + o.costo_acumulado_reproceso))costo_proyectado_ejecutado,
                        (o.total_ppto - (o.costo_acumulado_regular + o.costo_acumulado_adicional + o.costo_acumulado_reproceso))utilidad_por_partida,
                        ((o.total_ppto - (o.costo_acumulado_regular + o.costo_acumulado_adicional + o.costo_acumulado_reproceso)) / o.presupuesto) *100  margen_ejecutado,
                        (o.margen_esperado) - (((o.total_ppto - (o.costo_acumulado_regular + o.costo_acumulado_adicional + o.costo_acumulado_reproceso)) / o.presupuesto) *100)  margen_proy_ejecutado
                        from (select 
                        l.id,
                        l.ids_project,
                        p.code partida,
                        p.name partida_name,
                        l.presupuesto,	
                        l.presupuesto_adicional,	
                        (l.presupuesto + l.presupuesto_adicional) total_ppto,	
                        l.margen_esperado,	
                        (l.presupuesto - (l.presupuesto*(l.margen_esperado/100)))ppto_costo_base,	
                        case when ((l.presupuesto_adicional) - (l.presupuesto_adicional * (l.presupuesto - (l.presupuesto*(l.margen_esperado/100)))))>0 then ((l.presupuesto_adicional) - (l.presupuesto_adicional * (l.presupuesto - (l.presupuesto*(l.margen_esperado/100))))) else 0 end costo_adicional_reproceso,
                        case when pr.costo_acumulado_regular is null then 0 else pr.costo_acumulado_regular  end costo_acumulado_regular,	
                        case when pa.costo_acumulado_adicional is null then 0 else pa.costo_acumulado_adicional end costo_acumulado_adicional,
                        case when pp.costo_acumulado_reproceso is null then 0 else pp.costo_acumulado_reproceso  end costo_acumulado_reproceso
                        from project_line l
                        inner join account_budget_post p on p.id= l.partida
                        left join (select account_analytic_id,sub_partida,sum(precio_total_soles) costo_acumulado_regular  from purchase_order_line  where state in ('purchase','done') and tipo_gasto='regular' group by account_analytic_id,sub_partida) pr
                                    on pr.account_analytic_id = l.account_analytic_id  and pr.sub_partida = l.partida
                        left join (select account_analytic_id,sub_partida,sum(precio_total_soles) costo_acumulado_adicional  from purchase_order_line  where state in ('purchase','done') and tipo_gasto='adicional' group by account_analytic_id,sub_partida) pa
                                    on pa.account_analytic_id = l.account_analytic_id  and pa.sub_partida = l.partida
                        left join (select account_analytic_id,sub_partida,sum(precio_total_soles) costo_acumulado_reproceso  from purchase_order_line  where state in ('purchase','done') and tipo_gasto='reproceso' group by account_analytic_id,sub_partida) pp
                                    on pp.account_analytic_id = l.account_analytic_id  and pp.sub_partida = l.partida
                        ) o



        )""")