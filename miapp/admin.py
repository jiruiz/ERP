from django.contrib import admin

# Register your models here.
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from django.urls import reverse
from django.db.models import Sum, Count
from django.utils import timezone
from .models import *


# =============================================
# CONFIGURACIÓN BASE
# =============================================

@admin.register(Empresa)
class EmpresaAdmin(admin.ModelAdmin):
    list_display = ['razon_social', 'nombre_comercial', 'cuit', 'moneda_default', 'activa', 'fecha_creacion']
    list_filter = ['activa', 'moneda_default', 'fecha_creacion']
    search_fields = ['razon_social', 'nombre_comercial', 'cuit']
    ordering = ['razon_social']
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('razon_social', 'nombre_comercial', 'cuit')
        }),
        ('Contacto', {
            'fields': ('direccion', 'telefono', 'email')
        }),
        ('Configuración', {
            'fields': ('moneda_default', 'fecha_inicio_actividad', 'activa')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            total_usuarios=Count('usuarios'),
            total_productos=Count('productos')
        )


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    list_display = ['username', 'get_full_name', 'empresa', 'rol', 'email', 'is_active', 'date_joined']
    list_filter = ['rol', 'empresa', 'is_active', 'date_joined']
    search_fields = ['username', 'first_name', 'last_name', 'email']
    ordering = ['username']
    
    fieldsets = UserAdmin.fieldsets + (
        ('Información Empresarial', {
            'fields': ('empresa', 'rol', 'telefono')
        }),
    )
    
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Información Empresarial', {
            'fields': ('empresa', 'rol', 'telefono')
        }),
    )


# =============================================
# PLAN CONTABLE
# =============================================

@admin.register(PlanContable)
class PlanContableAdmin(admin.ModelAdmin):
    list_display = ['codigo', 'nombre', 'tipo_cuenta', 'naturaleza', 'empresa', 'es_cuenta_madre', 'acepta_movimientos']
    list_filter = ['empresa', 'tipo_cuenta', 'naturaleza', 'es_cuenta_madre', 'acepta_movimientos']
    search_fields = ['codigo', 'nombre']
    ordering = ['empresa', 'codigo']
    list_per_page = 50
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('empresa', 'codigo', 'nombre', 'descripcion')
        }),
        ('Clasificación Contable', {
            'fields': ('tipo_cuenta', 'naturaleza', 'cuenta_padre')
        }),
        ('Configuración', {
            'fields': ('es_cuenta_madre', 'acepta_movimientos', 'activa')
        }),
    )


@admin.register(Moneda)
class MonedaAdmin(admin.ModelAdmin):
    list_display = ['codigo', 'nombre', 'simbolo', 'activa']
    list_filter = ['activa']
    search_fields = ['codigo', 'nombre']
    ordering = ['codigo']


@admin.register(TipoCambio)
class TipoCambioAdmin(admin.ModelAdmin):
    list_display = ['fecha', 'moneda_origen', 'moneda_destino', 'tipo_cambio']
    list_filter = ['fecha', 'moneda_origen', 'moneda_destino']
    ordering = ['-fecha']
    date_hierarchy = 'fecha'


# =============================================
# TERCEROS
# =============================================

@admin.register(Tercero)
class TerceroAdmin(admin.ModelAdmin):
    list_display = ['razon_social', 'tipo', 'numero_documento', 'telefono', 'email', 'empresa', 'activo']
    list_filter = ['empresa', 'tipo', 'tipo_documento', 'activo']
    search_fields = ['razon_social', 'nombre_fantasia', 'numero_documento', 'email']
    ordering = ['razon_social']
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('empresa', 'tipo', 'razon_social', 'nombre_fantasia')
        }),
        ('Documentación', {
            'fields': ('tipo_documento', 'numero_documento')
        }),
        ('Contacto', {
            'fields': ('direccion', 'telefono', 'email')
        }),
        ('Condiciones Comerciales', {
            'fields': ('limite_credito', 'dias_credito', 'descuento_default')
        }),
        ('Configuración Contable', {
            'fields': ('cuenta_contable_cliente', 'cuenta_contable_proveedor')
        }),
        ('Estado', {
            'fields': ('activo',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('empresa')


# =============================================
# PRODUCTOS E INVENTARIO
# =============================================

@admin.register(CategoriaProducto)
class CategoriaProductoAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'empresa', 'padre', 'get_productos_count']
    list_filter = ['empresa', 'padre']
    search_fields = ['nombre']
    ordering = ['empresa', 'nombre']
    
    def get_productos_count(self, obj):
        return obj.productos.count()
    get_productos_count.short_description = 'Productos'
    
    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('productos')


class StockInline(admin.TabularInline):
    model = Stock
    extra = 0
    readonly_fields = ['cantidad_disponible', 'ultima_actualizacion']
    fields = ['almacen', 'cantidad', 'cantidad_reservada', 'cantidad_disponible', 'costo_promedio']


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = [
        'sku', 'nombre', 'categoria', 'precio_venta', 'precio_costo', 
        'get_stock_total', 'unidad_medida', 'empresa', 'activo'
    ]
    list_filter = [
        'empresa', 'categoria', 'unidad_medida', 'es_servicio', 
        'maneja_stock', 'activo', 'fecha_creacion'
    ]
    search_fields = ['sku', 'codigo_barras', 'nombre', 'descripcion']
    ordering = ['sku', 'nombre']
    list_per_page = 50
    inlines = [StockInline]
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('empresa', 'sku', 'codigo_barras', 'nombre', 'descripcion', 'categoria')
        }),
        ('Clasificación', {
            'fields': ('unidad_medida', 'es_servicio', 'maneja_stock')
        }),
        ('Precios', {
            'fields': ('precio_venta', 'precio_costo', 'margen_ganancia', 'alicuota_iva')
        }),
        ('Control de Stock', {
            'fields': ('stock_minimo', 'stock_maximo', 'punto_reorden')
        }),
        ('Características Físicas', {
            'fields': ('peso', 'volumen')
        }),
        ('Configuración Contable', {
            'fields': ('cuenta_contable_ventas', 'cuenta_contable_compras', 'cuenta_contable_inventario')
        }),
        ('Estado', {
            'fields': ('activo',)
        }),
    )
    
    def get_stock_total(self, obj):
        total = obj.stocks.aggregate(total=Sum('cantidad'))['total'] or 0
        color = 'red' if total <= obj.stock_minimo else 'green'
        return format_html('<span style="color: {};">{}</span>', color, total)
    get_stock_total.short_description = 'Stock Total'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('empresa', 'categoria').prefetch_related('stocks')


@admin.register(Almacen)
class AlmacenAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'codigo', 'empresa', 'es_principal', 'activo']
    list_filter = ['empresa', 'es_principal', 'activo']
    search_fields = ['nombre', 'codigo']
    ordering = ['empresa', 'nombre']


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = [
        'producto', 'almacen', 'cantidad', 'cantidad_reservada', 
        'cantidad_disponible', 'costo_promedio', 'ultima_actualizacion'
    ]
    list_filter = ['empresa', 'almacen', 'ultima_actualizacion']
    search_fields = ['producto__nombre', 'producto__sku', 'almacen__nombre']
    ordering = ['producto__nombre']
    readonly_fields = ['cantidad_disponible', 'ultima_actualizacion']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('producto', 'almacen', 'empresa')


# =============================================
# DOCUMENTOS COMERCIALES
# =============================================

@admin.register(TipoDocumento)
class TipoDocumentoAdmin(admin.ModelAdmin):
    list_display = ['codigo', 'nombre', 'clase', 'afecta_stock', 'afecta_cuentas', 'signo', 'activo']
    list_filter = ['empresa', 'clase', 'afecta_stock', 'afecta_cuentas', 'activo']
    ordering = ['empresa', 'clase', 'codigo']


class LineaDocumentoInline(admin.TabularInline):
    model = LineaDocumento
    extra = 0
    fields = ['producto', 'almacen', 'cantidad', 'precio_unitario', 'descuento', 'subtotal', 'importe_iva']
    readonly_fields = ['subtotal', 'importe_iva']


@admin.register(Documento)
class DocumentoAdmin(admin.ModelAdmin):
    list_display = [
        'numero', 'tipo_documento', 'tercero', 'fecha', 'total', 
        'moneda', 'estado', 'empresa'
    ]
    list_filter = [
        'empresa', 'tipo_documento', 'estado', 'fecha', 'moneda'
    ]
    search_fields = ['numero', 'tercero__razon_social', 'observaciones']
    ordering = ['-fecha', '-numero']
    date_hierarchy = 'fecha'
    inlines = [LineaDocumentoInline]
    readonly_fields = ['subtotal', 'impuestos', 'total']
    
    fieldsets = (
        ('Información del Documento', {
            'fields': ('empresa', 'tipo_documento', 'numero', 'fecha', 'fecha_vencimiento')
        }),
        ('Tercero', {
            'fields': ('tercero',)
        }),
        ('Importes', {
            'fields': ('subtotal', 'descuento', 'impuestos', 'total')
        }),
        ('Moneda', {
            'fields': ('moneda', 'tipo_cambio')
        }),
        ('Control Fiscal', {
            'fields': ('cae', 'fecha_vto_cae')
        }),
        ('Estado y Observaciones', {
            'fields': ('estado', 'observaciones')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'empresa', 'tipo_documento', 'tercero', 'moneda', 'usuario_creacion'
        )


# =============================================
# CONTABILIDAD
# =============================================

class MovimientoContableInline(admin.TabularInline):
    model = MovimientoContable
    extra = 0
    fields = ['cuenta', 'tercero', 'debe', 'haber', 'descripcion']


@admin.register(AsientoContable)
class AsientoContableAdmin(admin.ModelAdmin):
    list_display = ['numero', 'fecha', 'descripcion', 'total_debe', 'total_haber', 'estado', 'empresa']
    list_filter = ['empresa', 'estado', 'fecha']
    search_fields = ['numero', 'descripcion']
    ordering = ['-fecha', '-numero']
    date_hierarchy = 'fecha'
    readonly_fields = ['total_debe', 'total_haber']
    inlines = [MovimientoContableInline]
    
    fieldsets = (
        ('Información del Asiento', {
            'fields': ('empresa', 'numero', 'fecha', 'descripcion')
        }),
        ('Documento Origen', {
            'fields': ('documento_origen',)
        }),
        ('Totales', {
            'fields': ('total_debe', 'total_haber')
        }),
        ('Estado', {
            'fields': ('estado',)
        }),
    )


@admin.register(MovimientoContable)
class MovimientoContableAdmin(admin.ModelAdmin):
    list_display = ['asiento', 'cuenta', 'tercero', 'debe', 'haber', 'descripcion']
    list_filter = ['asiento__empresa', 'cuenta__tipo_cuenta', 'asiento__fecha']
    search_fields = ['cuenta__nombre', 'tercero__razon_social', 'descripcion']
    ordering = ['-asiento__fecha', 'asiento__numero']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('asiento', 'cuenta', 'tercero')


# =============================================
# CAJA Y BANCOS
# =============================================

@admin.register(CuentaBancaria)
class CuentaBancariaAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'banco', 'numero_cuenta', 'moneda', 'saldo_actual', 'activa']
    list_filter = ['empresa', 'banco', 'moneda', 'activa']
    search_fields = ['nombre', 'banco', 'numero_cuenta', 'cbu', 'alias']
    ordering = ['nombre']
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('empresa', 'nombre', 'banco')
        }),
        ('Datos Bancarios', {
            'fields': ('numero_cuenta', 'cbu', 'alias')
        }),
        ('Configuración Financiera', {
            'fields': ('moneda', 'saldo_inicial', 'saldo_actual')
        }),
        ('Configuración Contable', {
            'fields': ('cuenta_contable',)
        }),
        ('Estado', {
            'fields': ('activa',)
        }),
    )


@admin.register(MovimientoBanco)
class MovimientoBancoAdmin(admin.ModelAdmin):
    list_display = [
        'fecha', 'cuenta_bancaria', 'tipo_movimiento', 'importe', 
        'tercero', 'conciliado', 'saldo_nuevo'
    ]
    list_filter = [
        'cuenta_bancaria__empresa', 'cuenta_bancaria', 'tipo_movimiento', 
        'conciliado', 'fecha'
    ]
    search_fields = [
        'descripcion', 'numero_operacion', 'tercero__razon_social'
    ]
    ordering = ['-fecha', '-id']
    date_hierarchy = 'fecha'
    
    fieldsets = (
        ('Información del Movimiento', {
            'fields': ('cuenta_bancaria', 'fecha', 'tipo_movimiento', 'importe')
        }),
        ('Detalles', {
            'fields': ('numero_operacion', 'descripcion', 'tercero')
        }),
        ('Documento', {
            'fields': ('documento_origen',)
        }),
        ('Saldos', {
            'fields': ('saldo_anterior', 'saldo_nuevo')
        }),
        ('Conciliación', {
            'fields': ('conciliado', 'fecha_conciliacion')
        }),
    )


# =============================================
# COBRANZAS Y PAGOS
# =============================================

@admin.register(FormaPago)
class FormaPagoAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'tipo', 'tiene_comision', 'porcentaje_comision', 'es_diferido', 'activa']
    list_filter = ['empresa', 'tipo', 'tiene_comision', 'es_diferido', 'activa']
    search_fields = ['nombre', 'codigo']
    ordering = ['nombre']


class DetalleCobranzaInline(admin.TabularInline):
    model = DetalleCobranza
    extra = 0
    fields = ['forma_pago', 'importe', 'numero_cheque', 'fecha_vencimiento', 'numero_operacion']


class AplicacionCobranzaInline(admin.TabularInline):
    model = AplicacionCobranza
    extra = 0
    fields = ['documento', 'importe_aplicado']


@admin.register(Cobranza)
class CobranzaAdmin(admin.ModelAdmin):
    list_display = ['numero', 'fecha', 'cliente', 'importe_total', 'moneda', 'estado']
    list_filter = ['empresa', 'estado', 'fecha', 'moneda']
    search_fields = ['numero', 'cliente__razon_social', 'observaciones']
    ordering = ['-fecha', '-numero']
    date_hierarchy = 'fecha'
    inlines = [DetalleCobranzaInline, AplicacionCobranzaInline]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('cliente', 'moneda', 'empresa')


class DetallePagoInline(admin.TabularInline):
    model = DetallePago
    extra = 0
    fields = ['forma_pago', 'importe', 'numero_cheque', 'fecha_vencimiento', 'numero_operacion']


class AplicacionPagoInline(admin.TabularInline):
    model = AplicacionPago
    extra = 0
    fields = ['documento', 'importe_aplicado']


@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    list_display = ['numero', 'fecha', 'proveedor', 'importe_total', 'moneda', 'estado']
    list_filter = ['empresa', 'estado', 'fecha', 'moneda']
    search_fields = ['numero', 'proveedor__razon_social', 'observaciones']
    ordering = ['-fecha', '-numero']
    date_hierarchy = 'fecha'
    inlines = [DetallePagoInline, AplicacionPagoInline]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('proveedor', 'moneda', 'empresa')


# =============================================
# STOCK Y MOVIMIENTOS
# =============================================

@admin.register(MovimientoStock)
class MovimientoStockAdmin(admin.ModelAdmin):
    list_display = [
        'fecha', 'producto', 'almacen', 'tipo_movimiento', 
        'cantidad', 'cantidad_nueva', 'costo_unitario', 'usuario'
    ]
    list_filter = [
        'empresa', 'tipo_movimiento', 'fecha', 'almacen'
    ]
    search_fields = [
        'producto__nombre', 'producto__sku', 'referencia', 'observaciones'
    ]
    ordering = ['-fecha']
    date_hierarchy = 'fecha'
    readonly_fields = ['fecha', 'costo_total']
    
    fieldsets = (
        ('Información del Movimiento', {
            'fields': ('empresa', 'producto', 'almacen', 'tipo_movimiento')
        }),
        ('Cantidades', {
            'fields': ('cantidad', 'cantidad_anterior', 'cantidad_nueva')
        }),
        ('Costos', {
            'fields': ('costo_unitario', 'costo_total')
        }),
        ('Referencias', {
            'fields': ('documento_origen', 'referencia', 'observaciones')
        }),
        ('Auditoría', {
            'fields': ('usuario', 'fecha')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'producto', 'almacen', 'usuario', 'empresa'
        )


# =============================================
# REPORTES Y ANÁLISIS
# =============================================

@admin.register(Presupuesto)
class PresupuestoAdmin(admin.ModelAdmin):
    list_display = ['año', 'cuenta', 'total_anual', 'empresa']
    list_filter = ['empresa', 'año', 'cuenta__tipo_cuenta']
    search_fields = ['cuenta__nombre', 'observaciones']
    ordering = ['año', 'cuenta__codigo']
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('empresa', 'año', 'cuenta')
        }),
        ('Presupuesto Mensual', {
            'fields': (
                ('enero', 'febrero', 'marzo'),
                ('abril', 'mayo', 'junio'),
                ('julio', 'agosto', 'septiembre'),
                ('octubre', 'noviembre', 'diciembre')
            )
        }),
        ('Total', {
            'fields': ('total_anual',)
        }),
        ('Observaciones', {
            'fields': ('observaciones',)
        }),
    )
    
    readonly_fields = ['total_anual']


@admin.register(CierreContable)
class CierreContableAdmin(admin.ModelAdmin):
    list_display = [
        'periodo', 'tipo', 'fecha_desde', 'fecha_hasta', 
        'total_ingresos', 'total_gastos', 'resultado', 'cerrado'
    ]
    list_filter = ['empresa', 'tipo', 'cerrado', 'fecha_hasta']
    search_fields = ['periodo', 'observaciones']
    ordering = ['-fecha_hasta']
    readonly_fields = ['fecha_cierre', 'resultado']
    
    def get_readonly_fields(self, request, obj=None):
        if obj and obj.cerrado:
            return self.readonly_fields + [
                'periodo', 'tipo', 'fecha_desde', 'fecha_hasta',
                'total_ingresos', 'total_gastos'
            ]
        return self.readonly_fields


# =============================================
# CONFIGURACIONES
# =============================================

@admin.register(ConfiguracionEmpresa)
class ConfiguracionEmpresaAdmin(admin.ModelAdmin):
    list_display = ['empresa', 'metodo_valuacion', 'usa_facturacion_electronica', 'punto_venta']
    list_filter = ['metodo_valuacion', 'usa_facturacion_electronica', 'permitir_stock_negativo']
    
    fieldsets = (
        ('Numeración Automática', {
            'fields': (
                ('proximo_numero_factura_a', 'proximo_numero_factura_b'),
                ('proximo_numero_nota_credito', 'proximo_numero_remito'),
                ('proximo_numero_presupuesto', 'proximo_numero_cobranza'),
                ('proximo_numero_pago', 'proximo_numero_asiento')
            )
        }),
        ('Configuraciones Contables', {
            'fields': ('cuenta_caja', 'cuenta_iva_ventas', 'cuenta_iva_compras')
        }),
        ('Configuraciones de Stock', {
            'fields': (
                'metodo_valuacion', 'actualizar_precios_automatico', 
                'permitir_stock_negativo'
            )
        }),
        ('Configuraciones Fiscales', {
            'fields': ('punto_venta', 'usa_facturacion_electronica')
        }),
    )


# =============================================
# PERSONALIZACIÓN DEL ADMIN
# =============================================

admin.site.site_header = "Sistema ERP para PyMES"
admin.site.site_title = "ERP Admin"
admin.site.index_title = "Panel de Administración"

# Configurar filtros por defecto para el usuario actual
class BaseModelAdmin(admin.ModelAdmin):
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not request.user.is_superuser and hasattr(request.user, 'empresa'):
            return qs.filter(empresa=request.user.empresa)
        return qs
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'empresa' and not request.user.is_superuser:
            if hasattr(request.user, 'empresa'):
                kwargs['initial'] = request.user.empresa.id
                kwargs['disabled'] = True
        return super().formfield_for_foreignkey(db_field, request, **kwargs)