from . import models

# Herramientas genericas
def getDateYYYYMM(date):
	if date:
		return date.strftime("%Y%m")
	else:
		return ''
def getDateYYYYMMDD(date):
	if date:
		return date.strftime("%Y%m%d") ## ORIGINALMENTE SIN EL PLE-DIARI LAS FECHAS ESTABAN SEPARADAS CON -
	else:
		return ''