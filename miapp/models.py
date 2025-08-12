from django.db import models

# Create your models here.
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal


# =============================================
# CONFIGURACIÓN BASE Y USUARIOS
# =============================================

class Empresa(models.Model):
    razon_social = models.CharField(max_length=200)
    nombre_comercial = models.CharField(max_length=200, blank=True)
    cuit = models.CharField(max_length=20, blank=True, unique=True)
    direccion = models.TextField(blank=True)
    telefono = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    moneda_default = models.CharField(max_length=3, default='ARS')
    fecha_inicio_actividad = models.DateField(null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    activa = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = 'Empresa'
        verbose_name_plural = 'Empresas'
        ordering = ['razon_social']
    
    def __str__(self):
        return self.razon_social


class Usuario(AbstractUser):
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='usuarios', null=True, blank=True)
    telefono = models.CharField(max_length=50, blank=True)
    
    ROLES = [
        ('ADMIN', 'Administrador'),
        ('CONTADOR', 'Contador'),
        ('VENDEDOR', 'Vendedor'),
        ('COMPRADOR', 'Comprador'),
        ('ALMACENERO', 'Almacenero'),
        ('CONSULTA', 'Solo Consulta'),
    ]
    rol = models.CharField(max_length=20, choices=ROLES, default='CONSULTA')
    
    # Agregar related_name personalizados para evitar conflictos
    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name='groups',
        blank=True,
        help_text='The groups this user belongs to.',
        related_name='usuarios',  # Cambiar de 'user_set' a 'usuarios'
        related_query_name='usuario',
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name='user permissions',
        blank=True,
        help_text='Specific permissions for this user.',
        related_name='usuarios',  # Cambiar de 'user_set' a 'usuarios'
        related_query_name='usuario',
    )
    
    class Meta:
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'
    
    def __str__(self):
        return f"{self.get_full_name()} ({self.username})"
# =============================================
# PLAN CONTABLE Y CUENTAS
# =============================================

class PlanContable(models.Model):
    """Plan de cuentas contables de la empresa"""
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='plan_contable')
    codigo = models.CharField(max_length=20)  # Ej: 1.1.01.001
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)
    cuenta_padre = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, 
                                   related_name='subcuentas')
    
    TIPOS_CUENTA = [
        ('ACTIVO', 'Activo'),
        ('PASIVO', 'Pasivo'),
        ('PATRIMONIO', 'Patrimonio Neto'),
        ('INGRESO', 'Ingreso'),
        ('GASTO', 'Gasto'),
        ('COSTO', 'Costo'),
    ]
    tipo_cuenta = models.CharField(max_length=20, choices=TIPOS_CUENTA)
    
    NATURALEZA = [
        ('DEUDORA', 'Deudora'),
        ('ACREEDORA', 'Acreedora'),
    ]
    naturaleza = models.CharField(max_length=20, choices=NATURALEZA)
    
    es_cuenta_madre = models.BooleanField(default=False)  # Cuentas que agrupan otras
    acepta_movimientos = models.BooleanField(default=True)  # Si acepta asientos directos
    activa = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = 'Cuenta Contable'
        verbose_name_plural = 'Plan de Cuentas'
        unique_together = ['empresa', 'codigo']
        ordering = ['codigo']
    
    def __str__(self):
        return f"{self.codigo} - {self.nombre}"


class Moneda(models.Model):
    """Monedas para manejo de múltiples divisas"""
    codigo = models.CharField(max_length=3, unique=True)  # USD, EUR, ARS
    nombre = models.CharField(max_length=50)
    simbolo = models.CharField(max_length=5)
    activa = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.codigo} - {self.nombre}"


class TipoCambio(models.Model):
    """Tipos de cambio históricos"""
    moneda_origen = models.ForeignKey(Moneda, on_delete=models.CASCADE, related_name='cambios_origen')
    moneda_destino = models.ForeignKey(Moneda, on_delete=models.CASCADE, related_name='cambios_destino')
    fecha = models.DateField()
    tipo_cambio = models.DecimalField(max_digits=18, decimal_places=6)
    
    class Meta:
        unique_together = ['moneda_origen', 'moneda_destino', 'fecha']
        ordering = ['-fecha']


# =============================================
# TERCEROS (CLIENTES Y PROVEEDORES)
# =============================================

class Tercero(models.Model):
    """Entidad base para clientes, proveedores o ambos"""
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='terceros')
    
    TIPOS_TERCERO = [
        ('CLIENTE', 'Cliente'),
        ('PROVEEDOR', 'Proveedor'),
        ('AMBOS', 'Cliente y Proveedor'),
        ('EMPLEADO', 'Empleado'),
        ('OTRO', 'Otro'),
    ]
    tipo = models.CharField(max_length=20, choices=TIPOS_TERCERO)
    
    TIPOS_DOCUMENTO = [
        ('DNI', 'DNI'),
        ('CUIT', 'CUIT'),
        ('CUIL', 'CUIL'),
        ('PASSPORT', 'Pasaporte'),
        ('OTRO', 'Otro'),
    ]
    tipo_documento = models.CharField(max_length=20, choices=TIPOS_DOCUMENTO)
    numero_documento = models.CharField(max_length=20)
    
    razon_social = models.CharField(max_length=200)
    nombre_fantasia = models.CharField(max_length=200, blank=True)
    direccion = models.TextField(blank=True)
    telefono = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    
    # Condiciones comerciales
    limite_credito = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    dias_credito = models.PositiveIntegerField(default=0)
    descuento_default = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    cuenta_contable_cliente = models.ForeignKey(PlanContable, on_delete=models.SET_NULL, 
                                              null=True, blank=True, related_name='clientes')
    cuenta_contable_proveedor = models.ForeignKey(PlanContable, on_delete=models.SET_NULL, 
                                                null=True, blank=True, related_name='proveedores')
    
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Tercero'
        verbose_name_plural = 'Terceros'
        unique_together = ['empresa', 'tipo_documento', 'numero_documento']
        ordering = ['razon_social']
    
    def __str__(self):
        return f"{self.razon_social} ({self.numero_documento})"


# =============================================
# PRODUCTOS E INVENTARIO
# =============================================

class CategoriaProducto(models.Model):
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='categorias')
    nombre = models.CharField(max_length=150)
    descripcion = models.TextField(blank=True)
    padre = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, 
                             related_name='subcategorias')
    cuenta_contable_ventas = models.ForeignKey(PlanContable, on_delete=models.SET_NULL, 
                                             null=True, blank=True, related_name='cat_ventas')
    cuenta_contable_compras = models.ForeignKey(PlanContable, on_delete=models.SET_NULL, 
                                              null=True, blank=True, related_name='cat_compras')
    cuenta_contable_inventario = models.ForeignKey(PlanContable, on_delete=models.SET_NULL, 
                                                 null=True, blank=True, related_name='cat_inventario')
    
    class Meta:
        verbose_name = 'Categoría de Producto'
        verbose_name_plural = 'Categorías de Productos'
        unique_together = ['empresa', 'nombre']
        ordering = ['nombre']
    
    def __str__(self):
        return self.nombre


class Producto(models.Model):
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='productos')
    sku = models.CharField(max_length=100, blank=True, db_index=True)
    codigo_barras = models.CharField(max_length=50, blank=True, db_index=True)
    nombre = models.CharField(max_length=250)
    descripcion = models.TextField(blank=True)
    categoria = models.ForeignKey(CategoriaProducto, on_delete=models.SET_NULL, 
                                null=True, blank=True, related_name='productos')
    
    UNIDADES_MEDIDA = [
        ('UNIDAD', 'Unidad'),
        ('KG', 'Kilogramo'),
        ('LITRO', 'Litro'),
        ('METRO', 'Metro'),
        ('M2', 'Metro Cuadrado'),
        ('M3', 'Metro Cúbico'),
        ('CAJA', 'Caja'),
        ('PAQUETE', 'Paquete'),
        ('HORA', 'Hora'),
    ]
    unidad_medida = models.CharField(max_length=20, choices=UNIDADES_MEDIDA, default='UNIDAD')
    
    # Precios y costos
    precio_venta = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    precio_costo = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    margen_ganancia = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Control de stock
    stock_minimo = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    stock_maximo = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)
    punto_reorden = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    
    # Características físicas
    peso = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True)
    volumen = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True)
    
    # Configuración contable
    cuenta_contable_ventas = models.ForeignKey(PlanContable, on_delete=models.SET_NULL, 
                                             null=True, blank=True, related_name='prod_ventas')
    cuenta_contable_compras = models.ForeignKey(PlanContable, on_delete=models.SET_NULL, 
                                              null=True, blank=True, related_name='prod_compras')
    cuenta_contable_inventario = models.ForeignKey(PlanContable, on_delete=models.SET_NULL, 
                                                 null=True, blank=True, related_name='prod_inventario')
    
    # Impuestos
    alicuota_iva = models.DecimalField(max_digits=5, decimal_places=2, default=21.00)
    
    es_servicio = models.BooleanField(default=False)
    maneja_stock = models.BooleanField(default=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_modificacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'
        unique_together = [
            ['empresa', 'sku'],
        ]
        indexes = [
            models.Index(fields=['empresa', 'activo']),
            models.Index(fields=['empresa', 'categoria']),
            models.Index(fields=['nombre']),
        ]
        ordering = ['nombre']
    
    def __str__(self):
        return f"{self.nombre} ({self.sku or 'Sin SKU'})"


class Almacen(models.Model):
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='almacenes')
    nombre = models.CharField(max_length=200)
    codigo = models.CharField(max_length=50, blank=True)
    descripcion = models.TextField(blank=True)
    direccion = models.TextField(blank=True)
    es_principal = models.BooleanField(default=False)
    activo = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = 'Almacén'
        verbose_name_plural = 'Almacenes'
        unique_together = [['empresa', 'nombre']]
        ordering = ['nombre']
    
    def __str__(self):
        return f"{self.nombre}"


class Stock(models.Model):
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='stocks')
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name='stocks')
    almacen = models.ForeignKey(Almacen, on_delete=models.CASCADE, related_name='stocks')
    cantidad = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    cantidad_reservada = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    costo_promedio = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    ultima_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['empresa', 'producto', 'almacen']
        indexes = [
            models.Index(fields=['empresa', 'producto']),
            models.Index(fields=['empresa', 'almacen']),
        ]
    
    @property
    def cantidad_disponible(self):
        return self.cantidad - self.cantidad_reservada


# =============================================
# DOCUMENTOS COMERCIALES
# =============================================

class TipoDocumento(models.Model):
    """Tipos de documentos: Factura, Nota de Crédito, Remito, etc."""
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='tipos_documento')
    codigo = models.CharField(max_length=20)  # A, B, C, R, etc.
    nombre = models.CharField(max_length=100)
    
    CLASES = [
        ('VENTA', 'Venta'),
        ('COMPRA', 'Compra'),
        ('STOCK', 'Stock'),
        ('INTERNO', 'Interno'),
    ]
    clase = models.CharField(max_length=20, choices=CLASES)
    
    afecta_stock = models.BooleanField(default=False)
    afecta_cuentas = models.BooleanField(default=True)
    signo = models.IntegerField(default=1)  # 1 para suma, -1 para resta
    activo = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ['empresa', 'codigo', 'clase']
        ordering = ['clase', 'codigo']
    
    def __str__(self):
        return f"{self.clase} - {self.nombre}"


class Documento(models.Model):
    """Cabecera de documentos comerciales"""
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='documentos')
    tipo_documento = models.ForeignKey(TipoDocumento, on_delete=models.PROTECT, related_name='documentos')
    numero = models.CharField(max_length=50)
    fecha = models.DateField()
    fecha_vencimiento = models.DateField(null=True, blank=True)
    
    tercero = models.ForeignKey(Tercero, on_delete=models.PROTECT, related_name='documentos')
    
    subtotal = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    descuento = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    impuestos = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    moneda = models.ForeignKey(Moneda, on_delete=models.PROTECT, default=1)
    tipo_cambio = models.DecimalField(max_digits=18, decimal_places=6, default=1)
    
    observaciones = models.TextField(blank=True)
    
    ESTADOS = [
        ('BORRADOR', 'Borrador'),
        ('CONFIRMADO', 'Confirmado'),
        ('ANULADO', 'Anulado'),
        ('PAGADO', 'Pagado'),
        ('PARCIAL', 'Pago Parcial'),
    ]
    estado = models.CharField(max_length=20, choices=ESTADOS, default='BORRADOR')
    
    usuario_creacion = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name='documentos_creados')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_modificacion = models.DateTimeField(auto_now=True)
    
    # Campos para control fiscal
    cae = models.CharField(max_length=20, blank=True)  # Código de Autorización Electrónico
    fecha_vto_cae = models.DateField(null=True, blank=True)
    
    class Meta:
        unique_together = ['empresa', 'tipo_documento', 'numero']
        indexes = [
            models.Index(fields=['empresa', 'fecha']),
            models.Index(fields=['tercero', 'fecha']),
            models.Index(fields=['estado']),
        ]
        ordering = ['-fecha', '-numero']
    
    def __str__(self):
        return f"{self.tipo_documento.nombre} {self.numero}"


class LineaDocumento(models.Model):
    """Detalle de productos en documentos"""
    documento = models.ForeignKey(Documento, on_delete=models.CASCADE, related_name='lineas')
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT, related_name='lineas_documento')
    almacen = models.ForeignKey(Almacen, on_delete=models.PROTECT, null=True, blank=True)
    
    cantidad = models.DecimalField(max_digits=18, decimal_places=4)
    precio_unitario = models.DecimalField(max_digits=18, decimal_places=4)
    descuento = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    subtotal = models.DecimalField(max_digits=18, decimal_places=2)
    
    # Impuestos por línea
    alicuota_iva = models.DecimalField(max_digits=5, decimal_places=2, default=21.00)
    importe_iva = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    observaciones = models.CharField(max_length=500, blank=True)
    
    class Meta:
        ordering = ['id']
    
    def save(self, *args, **kwargs):
        # Calcular subtotal
        precio_con_descuento = self.precio_unitario * (1 - self.descuento / 100)
        self.subtotal = self.cantidad * precio_con_descuento
        self.importe_iva = self.subtotal * (self.alicuota_iva / 100)
        super().save(*args, **kwargs)


# =============================================
# CONTABILIDAD
# =============================================

class AsientoContable(models.Model):
    """Asientos contables del sistema"""
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='asientos')
    numero = models.CharField(max_length=50)
    fecha = models.DateField()
    descripcion = models.CharField(max_length=500)
    
    documento_origen = models.ForeignKey(Documento, on_delete=models.SET_NULL, 
                                       null=True, blank=True, related_name='asientos')
    
    total_debe = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total_haber = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    ESTADOS = [
        ('BORRADOR', 'Borrador'),
        ('CONFIRMADO', 'Confirmado'),
        ('ANULADO', 'Anulado'),
    ]
    estado = models.CharField(max_length=20, choices=ESTADOS, default='BORRADOR')
    
    usuario_creacion = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name='asientos_creados')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['empresa', 'numero']
        indexes = [
            models.Index(fields=['empresa', 'fecha']),
            models.Index(fields=['estado']),
        ]
        ordering = ['-fecha', '-numero']
    
    def clean(self):
        if self.total_debe != self.total_haber:
            raise ValidationError('El total del debe debe ser igual al total del haber')
    
    def __str__(self):
        return f"Asiento {self.numero} - {self.fecha}"


class MovimientoContable(models.Model):
    """Detalle de movimientos contables"""
    asiento = models.ForeignKey(AsientoContable, on_delete=models.CASCADE, related_name='movimientos')
    cuenta = models.ForeignKey(PlanContable, on_delete=models.PROTECT, related_name='movimientos')
    tercero = models.ForeignKey(Tercero, on_delete=models.SET_NULL, null=True, blank=True)
    
    debe = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    haber = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    descripcion = models.CharField(max_length=500, blank=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['cuenta', 'asiento']),
            models.Index(fields=['tercero']),
            models.Index(fields=['asiento']),
        ]
    
    def clean(self):
        if self.debe > 0 and self.haber > 0:
            raise ValidationError('Un movimiento no puede tener debe y haber al mismo tiempo')
        if self.debe == 0 and self.haber == 0:
            raise ValidationError('Un movimiento debe tener debe o haber mayor a cero')


# =============================================
# CAJA Y BANCOS
# =============================================

class CuentaBancaria(models.Model):
    """Cuentas bancarias de la empresa"""
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='cuentas_bancarias')
    nombre = models.CharField(max_length=200)
    banco = models.CharField(max_length=100)
    numero_cuenta = models.CharField(max_length=50)
    cbu = models.CharField(max_length=22, blank=True)
    alias = models.CharField(max_length=50, blank=True)
    
    moneda = models.ForeignKey(Moneda, on_delete=models.PROTECT)
    saldo_inicial = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    saldo_actual = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    cuenta_contable = models.ForeignKey(PlanContable, on_delete=models.SET_NULL, 
                                      null=True, blank=True, related_name='cuentas_bancarias')
    
    activa = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['empresa', 'numero_cuenta']
        ordering = ['nombre']
    
    def __str__(self):
        return f"{self.banco} - {self.numero_cuenta}"


class MovimientoBanco(models.Model):
    """Movimientos de cuentas bancarias"""
    cuenta_bancaria = models.ForeignKey(CuentaBancaria, on_delete=models.CASCADE, related_name='movimientos')
    fecha = models.DateField()
    numero_operacion = models.CharField(max_length=50, blank=True)
    
    TIPOS_MOVIMIENTO = [
        ('DEPOSITO', 'Depósito'),
        ('EXTRACCION', 'Extracción'),
        ('TRANSFERENCIA_IN', 'Transferencia Recibida'),
        ('TRANSFERENCIA_OUT', 'Transferencia Enviada'),
        ('DEBITO', 'Débito Automático'),
        ('CREDITO', 'Acreditación'),
        ('CHEQUE', 'Cheque'),
        ('INTERES', 'Interés'),
        ('COMISION', 'Comisión'),
    ]
    tipo_movimiento = models.CharField(max_length=30, choices=TIPOS_MOVIMIENTO)
    
    importe = models.DecimalField(max_digits=18, decimal_places=2)
    descripcion = models.CharField(max_length=500)
    
    tercero = models.ForeignKey(Tercero, on_delete=models.SET_NULL, null=True, blank=True)
    documento_origen = models.ForeignKey(Documento, on_delete=models.SET_NULL, null=True, blank=True)
    
    saldo_anterior = models.DecimalField(max_digits=18, decimal_places=2)
    saldo_nuevo = models.DecimalField(max_digits=18, decimal_places=2)
    
    conciliado = models.BooleanField(default=False)
    fecha_conciliacion = models.DateField(null=True, blank=True)
    
    usuario_creacion = models.ForeignKey(Usuario, on_delete=models.PROTECT)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['cuenta_bancaria', 'fecha']),
            models.Index(fields=['tipo_movimiento']),
            models.Index(fields=['conciliado']),
            models.Index(fields=['fecha']),
        ]
        ordering = ['-fecha', '-id']
    
    def __str__(self):
        return f"{self.tipo_movimiento} - {self.importe} ({self.fecha})"


# =============================================
# PRESUPUESTOS Y PROYECCIONES
# =============================================

class Presupuesto(models.Model):
    """Presupuestos anuales por cuenta contable"""
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='presupuestos')
    año = models.IntegerField()
    cuenta = models.ForeignKey(PlanContable, on_delete=models.CASCADE, related_name='presupuestos')
    
    enero = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    febrero = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    marzo = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    abril = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    mayo = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    junio = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    julio = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    agosto = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    septiembre = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    octubre = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    noviembre = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    diciembre = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    total_anual = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    observaciones = models.TextField(blank=True)
    
    usuario_creacion = models.ForeignKey(Usuario, on_delete=models.PROTECT)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_modificacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['empresa', 'año', 'cuenta']
        ordering = ['año', 'cuenta']
        indexes = [
            models.Index(fields=['empresa', 'año']),
            models.Index(fields=['cuenta']),
        ]
    
    def save(self, *args, **kwargs):
        self.total_anual = (
            self.enero + self.febrero + self.marzo + self.abril +
            self.mayo + self.junio + self.julio + self.agosto +
            self.septiembre + self.octubre + self.noviembre + self.diciembre
        )
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"Presupuesto {self.año} - {self.cuenta.nombre}"


# =============================================
# MOVIMIENTOS DE STOCK
# =============================================

class MovimientoStock(models.Model):
    """Registro de todos los movimientos de stock para trazabilidad"""
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='movimientos_stock')
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name='movimientos')
    almacen = models.ForeignKey(Almacen, on_delete=models.CASCADE, related_name='movimientos')
    
    TIPOS_MOVIMIENTO = [
        ('ENTRADA_COMPRA', 'Entrada por Compra'),
        ('SALIDA_VENTA', 'Salida por Venta'),
        ('ENTRADA_DEVOLUCION', 'Entrada por Devolución'),
        ('SALIDA_DEVOLUCION', 'Salida por Devolución'),
        ('AJUSTE_POSITIVO', 'Ajuste Positivo'),
        ('AJUSTE_NEGATIVO', 'Ajuste Negativo'),
        ('TRANSFERENCIA_SALIDA', 'Transferencia Salida'),
        ('TRANSFERENCIA_ENTRADA', 'Transferencia Entrada'),
        ('ENTRADA_PRODUCCION', 'Entrada por Producción'),
        ('SALIDA_CONSUMO', 'Salida por Consumo'),
    ]
    tipo_movimiento = models.CharField(max_length=30, choices=TIPOS_MOVIMIENTO)
    
    cantidad = models.DecimalField(max_digits=18, decimal_places=4)
    cantidad_anterior = models.DecimalField(max_digits=18, decimal_places=4)
    cantidad_nueva = models.DecimalField(max_digits=18, decimal_places=4)
    
    costo_unitario = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    costo_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    documento_origen = models.ForeignKey(Documento, on_delete=models.SET_NULL, null=True, blank=True)
    referencia = models.CharField(max_length=100, blank=True)
    observaciones = models.TextField(blank=True)
    
    usuario = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name='movimientos_stock')
    fecha = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['empresa', 'fecha']),
            models.Index(fields=['producto', 'fecha']),
            models.Index(fields=['almacen', 'fecha']),
            models.Index(fields=['tipo_movimiento', 'fecha']),
        ]
        ordering = ['-fecha']
    
    def save(self, *args, **kwargs):
        self.costo_total = self.cantidad * self.costo_unitario
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.tipo_movimiento} - {self.producto.nombre} ({self.cantidad})"


# =============================================
# COBRANZAS Y PAGOS
# =============================================

class FormaPago(models.Model):
    """Formas de pago: Efectivo, Tarjeta, Transferencia, etc."""
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='formas_pago')
    nombre = models.CharField(max_length=100)
    codigo = models.CharField(max_length=20)
    
    TIPOS = [
        ('EFECTIVO', 'Efectivo'),
        ('TRANSFERENCIA', 'Transferencia Bancaria'),
        ('TARJETA_DEBITO', 'Tarjeta de Débito'),
        ('TARJETA_CREDITO', 'Tarjeta de Crédito'),
        ('CHEQUE', 'Cheque'),
        ('CHEQUE_DIFERIDO', 'Cheque Diferido'),
        ('MERCADOPAGO', 'Mercado Pago'),
        ('CRIPTOMONEDA', 'Criptomoneda'),
        ('OTRO', 'Otro'),
    ]
    tipo = models.CharField(max_length=20, choices=TIPOS)
    
    # Para medios que tienen comisión
    tiene_comision = models.BooleanField(default=False)
    porcentaje_comision = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    comision_fija = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    # Para medios diferidos
    es_diferido = models.BooleanField(default=False)
    dias_acreditacion = models.PositiveIntegerField(default=0)
    
    cuenta_contable = models.ForeignKey(PlanContable, on_delete=models.SET_NULL, 
                                      null=True, blank=True, related_name='formas_pago')
    cuenta_bancaria = models.ForeignKey(CuentaBancaria, on_delete=models.SET_NULL, 
                                      null=True, blank=True, related_name='formas_pago')
    
    activa = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ['empresa', 'codigo']
        ordering = ['nombre']
    
    def __str__(self):
        return self.nombre


class Cobranza(models.Model):
    """Registro de cobranzas a clientes"""
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='cobranzas')
    numero = models.CharField(max_length=50)
    fecha = models.DateField()
    cliente = models.ForeignKey(Tercero, on_delete=models.PROTECT, related_name='cobranzas')
    
    importe_total = models.DecimalField(max_digits=18, decimal_places=2)
    moneda = models.ForeignKey(Moneda, on_delete=models.PROTECT)
    tipo_cambio = models.DecimalField(max_digits=18, decimal_places=6, default=1)
    
    observaciones = models.TextField(blank=True)
    
    ESTADOS = [
        ('BORRADOR', 'Borrador'),
        ('CONFIRMADO', 'Confirmado'),
        ('ANULADO', 'Anulado'),
    ]
    estado = models.CharField(max_length=20, choices=ESTADOS, default='BORRADOR')
    
    usuario_creacion = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name='cobranzas_creadas')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['empresa', 'numero']
        indexes = [
            models.Index(fields=['empresa', 'fecha']),
            models.Index(fields=['cliente', 'fecha']),
            models.Index(fields=['estado']),
        ]
        ordering = ['-fecha', '-numero']
    
    def __str__(self):
        return f"Cobranza {self.numero} - {self.cliente.razon_social}"


class DetalleCobranza(models.Model):
    """Detalle de formas de pago en cobranzas"""
    cobranza = models.ForeignKey(Cobranza, on_delete=models.CASCADE, related_name='detalles')
    forma_pago = models.ForeignKey(FormaPago, on_delete=models.PROTECT)
    importe = models.DecimalField(max_digits=18, decimal_places=2)
    
    # Para cheques
    numero_cheque = models.CharField(max_length=50, blank=True)
    fecha_vencimiento = models.DateField(null=True, blank=True)
    banco_emisor = models.CharField(max_length=100, blank=True)
    
    # Para transferencias
    numero_operacion = models.CharField(max_length=100, blank=True)
    
    observaciones = models.CharField(max_length=500, blank=True)
    
    class Meta:
        ordering = ['id']


class AplicacionCobranza(models.Model):
    """Aplicación de cobranzas a facturas específicas"""
    cobranza = models.ForeignKey(Cobranza, on_delete=models.CASCADE, related_name='aplicaciones')
    documento = models.ForeignKey(Documento, on_delete=models.CASCADE, related_name='aplicaciones_cobranza')
    importe_aplicado = models.DecimalField(max_digits=18, decimal_places=2)
    
    class Meta:
        unique_together = ['cobranza', 'documento']


class Pago(models.Model):
    """Registro de pagos a proveedores"""
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='pagos')
    numero = models.CharField(max_length=50)
    fecha = models.DateField()
    proveedor = models.ForeignKey(Tercero, on_delete=models.PROTECT, related_name='pagos')
    
    importe_total = models.DecimalField(max_digits=18, decimal_places=2)
    moneda = models.ForeignKey(Moneda, on_delete=models.PROTECT)
    tipo_cambio = models.DecimalField(max_digits=18, decimal_places=6, default=1)
    
    observaciones = models.TextField(blank=True)
    
    ESTADOS = [
        ('BORRADOR', 'Borrador'),
        ('CONFIRMADO', 'Confirmado'),
        ('ANULADO', 'Anulado'),
    ]
    estado = models.CharField(max_length=20, choices=ESTADOS, default='BORRADOR')
    
    usuario_creacion = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name='pagos_creados')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['empresa', 'numero']
        indexes = [
            models.Index(fields=['empresa', 'fecha']),
            models.Index(fields=['proveedor', 'fecha']),
            models.Index(fields=['estado']),
        ]
        ordering = ['-fecha', '-numero']
    
    def __str__(self):
        return f"Pago {self.numero} - {self.proveedor.razon_social}"


class DetallePago(models.Model):
    """Detalle de formas de pago en pagos"""
    pago = models.ForeignKey(Pago, on_delete=models.CASCADE, related_name='detalles')
    forma_pago = models.ForeignKey(FormaPago, on_delete=models.PROTECT)
    importe = models.DecimalField(max_digits=18, decimal_places=2)
    
    numero_cheque = models.CharField(max_length=50, blank=True)
    fecha_vencimiento = models.DateField(null=True, blank=True)
    numero_operacion = models.CharField(max_length=100, blank=True)
    
    observaciones = models.CharField(max_length=500, blank=True)
    
    class Meta:
        ordering = ['id']


class AplicacionPago(models.Model):
    """Aplicación de pagos a facturas específicas"""
    pago = models.ForeignKey(Pago, on_delete=models.CASCADE, related_name='aplicaciones')
    documento = models.ForeignKey(Documento, on_delete=models.CASCADE, related_name='aplicaciones_pago')
    importe_aplicado = models.DecimalField(max_digits=18, decimal_places=2)
    
    class Meta:
        unique_together = ['pago', 'documento']


# =============================================
# REPORTES Y ANÁLISIS
# =============================================

class CierreContable(models.Model):
    """Cierres contables mensuales/anuales"""
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='cierres')
    periodo = models.CharField(max_length=7)  # YYYY-MM o YYYY para anuales
    
    TIPOS_CIERRE = [
        ('MENSUAL', 'Mensual'),
        ('ANUAL', 'Anual'),
    ]
    tipo = models.CharField(max_length=10, choices=TIPOS_CIERRE)
    
    fecha_cierre = models.DateTimeField(auto_now_add=True)
    fecha_desde = models.DateField()
    fecha_hasta = models.DateField()
    
    # Resumen del período
    total_ingresos = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total_gastos = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    resultado = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    # Estado del cierre
    cerrado = models.BooleanField(default=False)
    observaciones = models.TextField(blank=True)
    
    usuario_cierre = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name='cierres_realizados')
    
    class Meta:
        unique_together = ['empresa', 'periodo', 'tipo']
        ordering = ['-fecha_hasta']
    
    def __str__(self):
        return f"Cierre {self.tipo} {self.periodo}"


# =============================================
# CONFIGURACIONES ADICIONALES
# =============================================

class ConfiguracionEmpresa(models.Model):
    """Configuraciones específicas de cada empresa"""
    empresa = models.OneToOneField(Empresa, on_delete=models.CASCADE, related_name='configuracion')
    
    # Numeración automática
    proximo_numero_factura_a = models.PositiveIntegerField(default=1)
    proximo_numero_factura_b = models.PositiveIntegerField(default=1)
    proximo_numero_nota_credito = models.PositiveIntegerField(default=1)
    proximo_numero_remito = models.PositiveIntegerField(default=1)
    proximo_numero_presupuesto = models.PositiveIntegerField(default=1)
    proximo_numero_cobranza = models.PositiveIntegerField(default=1)
    proximo_numero_pago = models.PositiveIntegerField(default=1)
    proximo_numero_asiento = models.PositiveIntegerField(default=1)
    
    # Configuraciones contables
    cuenta_caja = models.ForeignKey(PlanContable, on_delete=models.SET_NULL, 
                                  null=True, blank=True, related_name='config_caja')
    cuenta_iva_ventas = models.ForeignKey(PlanContable, on_delete=models.SET_NULL, 
                                        null=True, blank=True, related_name='config_iva_ventas')
    cuenta_iva_compras = models.ForeignKey(PlanContable, on_delete=models.SET_NULL, 
                                         null=True, blank=True, related_name='config_iva_compras')
    
    # Configuraciones de stock
    metodo_valuacion = models.CharField(max_length=20, choices=[
        ('PROMEDIO', 'Costo Promedio'),
        ('FIFO', 'FIFO (Primero en Entrar, Primero en Salir)'),
        ('LIFO', 'LIFO (Último en Entrar, Primero en Salir)'),
    ], default='PROMEDIO')
    
    actualizar_precios_automatico = models.BooleanField(default=False)
    permitir_stock_negativo = models.BooleanField(default=False)
    
    # Configuraciones fiscales
    punto_venta = models.CharField(max_length=5, default='0001')
    usa_facturacion_electronica = models.BooleanField(default=False)
    
    class Meta:
        verbose_name = 'Configuración de Empresa'
        verbose_name_plural = 'Configuraciones de Empresas'
    
    def __str__(self):
        return f"Configuración - {self.empresa.razon_social}"


# =============================================
# SEÑALES PARA AUTOMATIZACIÓN
# =============================================

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver


@receiver(post_save, sender=Empresa)
def crear_configuracion_empresa(sender, instance, created, **kwargs):
    """Crear configuración automática al crear empresa"""
    if created:
        ConfiguracionEmpresa.objects.create(empresa=instance)


@receiver(pre_save, sender=Documento)
def calcular_totales_documento(sender, instance, **kwargs):
    """Calcular totales antes de guardar documento"""
    if instance.pk:  # Solo si ya existe
        lineas = instance.lineas.all()
        instance.subtotal = sum(linea.subtotal for linea in lineas)
        instance.impuestos = sum(linea.importe_iva for linea in lineas)
        instance.total = instance.subtotal + instance.impuestos - instance.descuento