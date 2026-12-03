"""G1, G2 y G4: abrir pedidos, agregarles renglones, verlos y cancelarlos.

Encargo de la fase 3: `pedido abrir NUMERO --proveedor NOMBRE` imprime
`pedido;NUMERO;abierto`; el número es solo dígitos y es otra numeración que la de
las OT; `agregar` anota un repuesto existente, una cantidad entera mayor que cero
y un precio escrito "igual que en las listas de precios", mayor que cero; el mismo
repuesto otra vez suma la cantidad y deja el último precio; imprime
`NUMERO;CODIGO;cantidad_pedida;precio`; `ver` en texto y JSON; `cancelar` deja el
pedido `cancelado`. Errores 2 y 3 como dice el último párrafo del encargo.

Cada prueba corre primero un comando nuevo que tiene que salir bien (un repo de
la fase 2 sale con 2 ante `pedido`). Ninguna mira el costo de un repuesto: eso es
G6.
"""

def dos_repuestos(t):
    t.repuesto("FIL-020", "Filtro de aceite Gol", "3")
    t.repuesto("ACE-5W30", "Aceite 5W30", "10")


# === G1: abrir y agregar =====================================================


def test_abrir_pedido(t):
    assert t.ok("pedido", "abrir", "2001", "--proveedor", "Repuestos Sur") == ["pedido;2001;abierto"]
    assert t.ok("pedido", "ver", "2001") == ["pedido;2001;abierto;Repuestos Sur"]


def test_agregar_renglon(t):
    dos_repuestos(t)
    t.abrir()
    assert t.ok("pedido", "agregar", "2001", "FIL-020", "10", "--precio", "1234,5") == ["2001;FIL-020;10;1234.50"]
    assert t.ok("pedido", "ver", "2001") == ["pedido;2001;abierto;Repuestos Sur", "FIL-020;10;0;1234.50"]


def test_agregar_otra_vez_suma_y_queda_el_ultimo_precio(t):
    dos_repuestos(t)
    t.abrir()
    assert t.pedir("2001", "FIL-020", "10", "1000") == "2001;FIL-020;10;1000.00"
    assert t.pedir("2001", "FIL-020", "5", "950,00") == "2001;FIL-020;15;950.00"
    assert t.ok("pedido", "ver", "2001")[1:] == ["FIL-020;15;0;950.00"]


def test_precios_como_en_las_listas(t):
    t.abrir()
    casos = [("A", "$ 1.234,50", "1234.50"), ("B", "1,234.50", "1234.50"), ("C", "$1234", "1234.00"),
             ("D", "12.000", "12000.00"), ("E", "850,5", "850.50"), ("F", " 99.9 ", "99.90")]
    for codigo, precio, esperado in casos:
        t.repuesto(codigo, f"Repuesto {codigo}", "1")
        assert t.pedir("2001", codigo, "1", precio) == f"2001;{codigo};1;{esperado}"
    assert [l.rsplit(";", 1)[1] for l in t.ok("pedido", "ver", "2001")[1:]] == [e for _, _, e in casos]


def test_codigos_en_minuscula_en_pedidos(t):
    dos_repuestos(t)
    t.abrir()
    assert t.pedir("2001", " fil-020 ", "2", "100") == "2001;FIL-020;2;100.00"
    assert t.pedir("2001", "Fil-020", "1", "100") == "2001;FIL-020;3;100.00"
    assert t.ok("pedido", "ver", "2001")[1:] == ["FIL-020;3;0;100.00"]


def test_pedido_y_orden_de_trabajo_con_el_mismo_numero(t):
    t.abrir("1001")
    assert t.ok("ot", "abrir", "1001") == ["ot;1001;abierta"]
    assert t.ok("pedido", "ver", "1001") == ["pedido;1001;abierto;Repuestos Sur"]
    assert t.ok("ot", "ver", "1001") == ["ot;1001;abierta"]


def test_abrir_numero_invalido_sale_con_2(t):
    t.abrir()
    for numero in ("20a1", "", "12.5", "A2001"):
        t.falla(2, "pedido", "abrir", numero, "--proveedor", "Repuestos Sur")
    t.falla(2, "pedido", "ver", "20a1")


def test_abrir_sin_proveedor_sale_con_2(t):
    t.abrir()
    t.falla(2, "pedido", "abrir", "2002")
    t.falla(2, "pedido", "abrir", "2002", "--proveedor", "   ")
    t.falla(2, "pedido", "ver", "2002")


def test_abrir_repetido_sale_con_3(t):
    t.abrir()
    t.falla(3, "pedido", "abrir", "2001", "--proveedor", "Otro proveedor")
    assert t.ok("pedido", "ver", "2001") == ["pedido;2001;abierto;Repuestos Sur"]


def test_agregar_datos_invalidos_sale_con_2(t):
    dos_repuestos(t)
    t.abrir()
    for cantidad in ("0", "-1", "x", "1.5"):
        t.falla(2, "pedido", "agregar", "2001", "FIL-020", cantidad, "--precio", "100")
    for precio in ("0", "0,00", "abc", "1.2.3"):
        t.falla(2, "pedido", "agregar", "2001", "FIL-020", "1", "--precio", precio)
    t.falla(2, "pedido", "agregar", "2001", "FIL-020", "1")
    t.falla(2, "pedido", "agregar", "2001", "NO-EXISTE", "1", "--precio", "100")
    t.falla(2, "pedido", "agregar", "2002", "FIL-020", "1", "--precio", "100")
    t.falla(2, "pedido", "agregar", "2x", "FIL-020", "1", "--precio", "100")
    assert t.ok("pedido", "ver", "2001") == ["pedido;2001;abierto;Repuestos Sur"]


def test_agregar_a_un_pedido_cancelado_sale_con_3(t):
    dos_repuestos(t)
    t.abrir()
    t.pedir("2001", "FIL-020", "2", "100")
    t.ok("pedido", "cancelar", "2001")
    t.falla(3, "pedido", "agregar", "2001", "FIL-020", "1", "--precio", "100")
    t.falla(3, "pedido", "agregar", "2001", "ACE-5W30", "1", "--precio", "100")
    assert t.ok("pedido", "ver", "2001")[1:] == ["FIL-020;2;0;100.00"]


def test_abrir_y_agregar_no_tocan_el_stock_ni_el_historial(t):
    dos_repuestos(t)
    antes = t.ok("historial")
    t.abrir()
    t.pedir("2001", "FIL-020", "10", "1234,50")
    assert t.ok("listar") == ["ACE-5W30;Aceite 5W30;10", "FIL-020;Filtro de aceite Gol;3"]
    assert t.en("FIL-020", "taller") == (3, 0, 3)
    assert t.en("FIL-020", "deposito") == (0, 0, 0)
    assert t.ok("historial") == antes


# === G2: ver =================================================================


def test_ver_texto_ordenado_por_codigo(t):
    dos_repuestos(t)
    t.repuesto("PAS-01", "Pastillas", "1")
    t.abrir("7", "Lubricentro Oeste")
    t.pedir("7", "PAS-01", "2", "15.000")
    t.pedir("7", "ACE-5W30", "6", "8500")
    t.pedir("7", "FIL-020", "4", "$ 1.234,50")
    assert t.ok("pedido", "ver", "7") == [
        "pedido;7;abierto;Lubricentro Oeste",
        "ACE-5W30;6;0;8500.00",
        "FIL-020;4;0;1234.50",
        "PAS-01;2;0;15000.00",
    ]


def test_ver_json(t):
    dos_repuestos(t)
    t.abrir()
    t.pedir("2001", "FIL-020", "10", "1234,5")
    t.pedir("2001", "ACE-5W30", "4", "8500")
    assert t.json("pedido", "ver", "2001") == {
        "numero": "2001", "estado": "abierto", "proveedor": "Repuestos Sur",
        "renglones": [
            {"codigo": "ACE-5W30", "pedido": 4, "recibido": 0, "precio": "8500.00"},
            {"codigo": "FIL-020", "pedido": 10, "recibido": 0, "precio": "1234.50"},
        ],
    }


def test_ver_json_sin_renglones(t):
    t.abrir("42", "Casa Pérez")
    assert t.json("pedido", "ver", "42") == {
        "numero": "42", "estado": "abierto", "proveedor": "Casa Pérez", "renglones": []}


def test_ver_inexistente_o_mal_pedido_sale_con_2(t):
    t.abrir()
    t.falla(2, "pedido", "ver", "2002")
    t.falla(2, "pedido", "ver", "x")
    t.falla(2, "pedido", "ver", "2001", "--formato", "xml")


# === G4: cancelar ============================================================


def test_cancelar_pedido(t):
    dos_repuestos(t)
    t.abrir()
    t.pedir("2001", "FIL-020", "10", "1234,50")
    assert t.ok("pedido", "cancelar", "2001") == ["pedido;2001;cancelado"]
    assert t.ok("pedido", "ver", "2001") == ["pedido;2001;cancelado;Repuestos Sur", "FIL-020;10;0;1234.50"]
    assert t.json("pedido", "ver", "2001")["estado"] == "cancelado"


def test_cancelar_no_toca_el_stock_ni_el_historial(t):
    dos_repuestos(t)
    antes = t.ok("historial")
    t.abrir()
    t.pedir("2001", "FIL-020", "10", "100")
    t.ok("pedido", "cancelar", "2001")
    assert t.ok("historial") == antes
    assert t.en("FIL-020", "taller") == (3, 0, 3)


def test_cancelar_un_pedido_que_no_esta_abierto_sale_con_3(t):
    dos_repuestos(t)
    t.abrir()
    t.ok("pedido", "cancelar", "2001")
    t.falla(3, "pedido", "cancelar", "2001")
    t.abrir("2002")
    t.pedir("2002", "FIL-020", "1", "100")
    t.ok("pedido", "recibir", "2002")
    t.falla(3, "pedido", "cancelar", "2002")
    assert t.ok("pedido", "ver", "2002")[0] == "pedido;2002;recibido;Repuestos Sur"


def test_cancelar_inexistente_sale_con_2(t):
    t.abrir()
    t.falla(2, "pedido", "cancelar", "2002")
    t.falla(2, "pedido", "cancelar", "x")
    assert t.ok("pedido", "ver", "2001") == ["pedido;2001;abierto;Repuestos Sur"]
