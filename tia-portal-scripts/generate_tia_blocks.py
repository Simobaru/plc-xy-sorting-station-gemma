# -*- coding: utf-8 -*-
"""
generate_tia_blocks.py
Sintetiza todos los bloques Ladder (LAD / KOP) en Openness XML V21, el bloque auxiliar
de temporizadores/contadores IEC (TON/CTU) y el manifiesto de PLC Tags para la
Estación Automatizada XY con Guía GEMMA de BaruCourier S.A.S. (S7-1200 CPU 1214C).
"""
import os
import csv
import xml.etree.ElementTree as ET
from xml.dom import minidom

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Sources_XML")
os.makedirs(OUT_DIR, exist_ok=True)


# ==============================================================================
# 1. DEFINICIÓN DE TAGS GLOBALES DEL PLC (14 DI / 10 DO + MARCAS GRAFCET/GEMMA)
# ==============================================================================
PLC_TAGS = [
    # --- 14 ENTRADAS DIGITALES (%I0.0 .. %I1.5) ---
    ("FC_X0", "Bool", "%I0.0", "Sensor 1: Final de carrera origen Eje X (X=0)"),
    ("FC_X1", "Bool", "%I0.1", "Sensor 2: Final de carrera destino Eje X (X=1)"),
    ("FC_Y0", "Bool", "%I0.2", "Sensor 3: Final de carrera origen Eje Y (Y=0)"),
    ("FC_Y1", "Bool", "%I0.3", "Sensor 4: Final de carrera destino/auditoria Eje Y (Y=1)"),
    ("FC_Z1", "Bool", "%I0.4", "Sensor 5: Final de carrera Z abajo (confirmacion P3)"),
    ("S_PRES", "Bool", "%I0.5", "Sensor 6: Presencia paquete en zona induccion"),
    ("S_QR_OK", "Bool", "%I0.6", "Sensor 7: Lectura QR valida (1=Destino, 0=Auditoria)"),
    ("S_MARCHA", "Bool", "%I0.7", "Pulsador NA: Marcha / Avance F5 / JOG F4"),
    ("S_PARO", "Bool", "%I1.0", "Pulsador NC: Parada solicitada fin de ciclo A2"),
    ("S_EMERG", "Bool", "%I1.1", "Seta NC: Parada de Emergencia D1"),
    ("S_REARME", "Bool", "%I1.2", "Pulsador NA: Rearme D2->A6 / Selector actuador F4"),
    ("SEL_M0", "Bool", "%I1.3", "Selector de Modo Bit 0 (00=F1,01=A2,10=F5,11=F4)"),
    ("SEL_M1", "Bool", "%I1.4", "Selector de Modo Bit 1 (00=F1,01=A2,10=F5,11=F4)"),
    ("S_FALLO", "Bool", "%I1.5", "Contacto NC: Rele termico / Falla externa D2"),

    # --- 10 SALIDAS DIGITALES (%Q0.0 .. %Q1.1) ---
    ("KM_X_POS", "Bool", "%Q0.0", "Actuador 1A: Motor Eje X Avance (X+)"),
    ("KM_X_NEG", "Bool", "%Q0.1", "Actuador 1B: Motor Eje X Retorno (X-)"),
    ("KM_Y_POS", "Bool", "%Q0.2", "Actuador 2A: Motor Eje Y Avance (Y+)"),
    ("KM_Y_NEG", "Bool", "%Q0.3", "Actuador 2B: Motor Eje Y Retorno (Y-)"),
    ("EV_Z", "Bool", "%Q0.4", "Actuador 3: Electrovalvula 5/2 Cilindro Z (descenso)"),
    ("EV_GRIP", "Bool", "%Q0.5", "Actuador 4: Electrovalvula Pinza/Ventosa sujecion"),
    ("EV_IND", "Bool", "%Q0.6", "Actuador 5: Electrovalvula Tope/Singulador induccion"),
    ("H_VERDE", "Bool", "%Q0.7", "Piloto Verde: Listo A1 / Produccion F1-A2"),
    ("H_ROJO", "Bool", "%Q1.0", "Piloto Rojo: Emergencia D1 / Falla D2"),
    ("H_AMBAR", "Bool", "%Q1.1", "Piloto Ambar: F4/F5/A6/Diagnostico D2/Auditoria QR"),

    # --- MARCAS GRAFCET DE SEGURIDAD (%M0.0 .. %M0.7) ---
    ("M_E_SEG0", "Bool", "%M0.0", "Etapa Seguridad: Operacion Normal"),
    ("M_E_D1", "Bool", "%M0.1", "Estado GEMMA D1: Parada de Emergencia"),
    ("M_E_D2", "Bool", "%M0.2", "Estado GEMMA D2: Diagnostico y tratamiento fallos"),
    ("M_Fallo_Emerg", "Bool", "%M0.3", "Causa fallo D2: Parada de emergencia activada"),
    ("M_Fallo_Ext", "Bool", "%M0.4", "Causa fallo D2: Rele termico / fallo externo"),
    ("M_Fallo_WD", "Bool", "%M0.5", "Causa fallo D2: Watchdog movimiento excedido"),
    ("M_Req_A6", "Bool", "%M0.6", "Orden de paso a A6 tras rearme D2"),
    ("M_Mov_Activo", "Bool", "%M0.7", "Movimiento en curso (habilita Watchdog 8s)"),

    # --- MARCAS GRAFCET DE CONDUCCION GEMMA (%M1.0 .. %M2.7) ---
    ("M_E_A1", "Bool", "%M1.0", "Estado GEMMA A1: Parada en estado inicial"),
    ("M_E_F1", "Bool", "%M1.1", "Estado GEMMA F1: Produccion normal (Automatico)"),
    ("M_E_A2", "Bool", "%M1.2", "Estado GEMMA A2: Parada solicitada fin de ciclo"),
    ("M_E_F5", "Bool", "%M1.3", "Estado GEMMA F5: Verificacion con orden (Etapa-Etapa)"),
    ("M_E_F4", "Bool", "%M1.4", "Estado GEMMA F4: Verificacion sin orden (Manual)"),
    ("M_E_A6", "Bool", "%M1.5", "Estado GEMMA A6: Puesta automatica en estado inicial"),
    ("M_CI", "Bool", "%M1.6", "Condiciones iniciales OK (FC_X0 & FC_Y0 & !FC_Z1)"),
    ("M_Perm_Trans", "Bool", "%M1.7", "Permiso de transicion para GRAFCET Produccion"),

    ("M_Sel_F1", "Bool", "%M2.0", "Selector decodificado 00: F1 Automatico"),
    ("M_Sel_A2", "Bool", "%M2.1", "Selector decodificado 01: A2 Ciclo a Ciclo"),
    ("M_Sel_F5", "Bool", "%M2.2", "Selector decodificado 10: F5 Etapa a Etapa"),
    ("M_Sel_F4", "Bool", "%M2.3", "Selector decodificado 11: F4 Manual"),
    ("M_FP_Marcha", "Bool", "%M2.4", "Flanco positivo pulsador S_MARCHA"),
    ("M_Prev_Marcha", "Bool", "%M2.5", "Memoria previa S_MARCHA"),
    ("M_FP_Rearme", "Bool", "%M2.6", "Flanco positivo pulsador S_REARME"),
    ("M_Prev_Rearme", "Bool", "%M2.7", "Memoria previa S_REARME"),

    # --- MARCAS GRAFCET DE PRODUCCION (%M3.0 .. %M4.7) ---
    ("M_E_P0", "Bool", "%M3.0", "Etapa P0: Reposo / Espera paquete"),
    ("M_E_P1", "Bool", "%M3.1", "Etapa P1: Induccion y lectura optica QR"),
    ("M_E_P2", "Bool", "%M3.2", "Etapa P2: Descenso Z para toma de bolsa"),
    ("M_E_P3", "Bool", "%M3.3", "Etapa P3: Sujecion pinza/ventosa (0.6s)"),
    ("M_E_P3B", "Bool", "%M3.4", "Etapa P3B: Ascenso Z seguro con bolsa"),
    ("M_E_P4A", "Bool", "%M3.5", "Etapa P4A: Traslado XY Destino Principal (X1,Y1)"),
    ("M_E_P4B", "Bool", "%M3.6", "Etapa P4B: Traslado Y Canastilla Auditoria (X0,Y1)"),
    ("M_E_P5", "Bool", "%M3.7", "Etapa P5: Descenso Z y confirmacion deposito P3"),
    ("M_E_P6", "Bool", "%M4.0", "Etapa P6: Liberacion pinza y ascenso Z"),
    ("M_E_P7", "Bool", "%M4.1", "Etapa P7: Retorno XY al origen (X0,Y0)"),
    ("M_Ruta_OK", "Bool", "%M4.2", "Memoria destino QR (1=Principal, 0=Auditoria)"),
    ("M_Ciclo_Fin", "Bool", "%M4.3", "Bandera fin de ciclo completo para A2->A1"),
    ("M_T_Scan_DN", "Bool", "%M4.4", "Temporizador lectura QR completado (1.0s)"),
    ("M_T_Grip_DN", "Bool", "%M4.5", "Temporizador sujecion pinza completado (0.6s)"),
    ("M_T_Rel_DN", "Bool", "%M4.6", "Temporizador liberacion pinza completado (0.5s)"),
    ("M_T_WD_DN", "Bool", "%M4.7", "Temporizador Watchdog vencido (8.0s)"),

    # --- MARCAS MODO MANUAL F4 (%M5.0 .. %M6.7) ---
    ("M_Man_Idx1", "Bool", "%M5.0", "Manual F4 Actuador 1: X+"),
    ("M_Man_Idx2", "Bool", "%M5.1", "Manual F4 Actuador 2: X-"),
    ("M_Man_Idx3", "Bool", "%M5.2", "Manual F4 Actuador 3: Y+"),
    ("M_Man_Idx4", "Bool", "%M5.3", "Manual F4 Actuador 4: Y-"),
    ("M_Man_Idx5", "Bool", "%M5.4", "Manual F4 Actuador 5: Cilindro Z"),
    ("M_Man_Idx6", "Bool", "%M5.5", "Manual F4 Actuador 6: Pinza/Ventosa"),
    ("M_Man_Idx7", "Bool", "%M5.6", "Manual F4 Actuador 7: Tope Induccion"),
    ("M_Man_Step", "Bool", "%M5.7", "Pulso cambio de actuador en modo F4"),

    ("M_Man_Jog_XPos", "Bool", "%M6.0", "Comando JOG manual X+"),
    ("M_Man_Jog_XNeg", "Bool", "%M6.1", "Comando JOG manual X-"),
    ("M_Man_Jog_YPos", "Bool", "%M6.2", "Comando JOG manual Y+"),
    ("M_Man_Jog_YNeg", "Bool", "%M6.3", "Comando JOG manual Y-"),
    ("M_Man_Jog_Z", "Bool", "%M6.4", "Comando JOG manual Cilindro Z"),
    ("M_Man_Jog_Grip", "Bool", "%M6.5", "Comando JOG manual Pinza"),
    ("M_Man_Jog_Ind", "Bool", "%M6.6", "Comando JOG manual Induccion"),
    ("M_Any_Prod", "Bool", "%M6.7", "Auxiliar: Produccion habilitada (F1/A2/F5)"),

    # --- PALABRAS DE DIAGNOSTICO Y CONTEO (%MW20 .. %MW26) ---
    ("MW_Codigo_Fallo", "Int", "%MW20", "Codigo D2: 0=OK, 1=Emerg, 2=Externo, 3=Watchdog"),
    ("MW_Actuador_Man", "Int", "%MW22", "Indice actuador activo en F4 (1..7)"),
    ("MW_Cont_OK", "Int", "%MW24", "Contador paquetes clasificados Destino Principal"),
    ("MW_Cont_Auditoria", "Int", "%MW26", "Contador paquetes desviados a Auditoria QR"),
]


# ==============================================================================
# 2. CONSTRUCTOR DE REDES LADDER (SimaticML FlgNet/v4 para TIA Portal V21)
# ==============================================================================
class LadNet:
    """Construye redes Ladder (LAD) con soporte de series, OR paralelo, SCoil, RCoil, Coil y Call."""
    def __init__(self, title: str, comment: str = ""):
        self.title = title
        self.comment = comment
        self.parts = []
        self.wires = []
        self._uid = 20

    def next_uid(self) -> int:
        self._uid += 1
        return self._uid

    def _add_access(self, name: str, scope: str = "GlobalVariable") -> int:
        u = self.next_uid()
        self.parts.append({"kind": "Access", "uid": u, "scope": scope, "name": name})
        return u

    def _add_part(self, name: str, negated: bool = False, card: int = None) -> int:
        u = self.next_uid()
        self.parts.append({"kind": "Part", "uid": u, "name": name, "negated": negated, "card": card})
        return u

    def _add_wire(self, conns):
        self.wires.append({"uid": self.next_uid(), "conns": conns})

    def _build_branch_series(self, contacts, source_conn):
        """Conecta una serie de contactos (name, neg) desde source_conn y retorna (last_uid, 'out')."""
        prev = source_conn
        for item in contacts:
            name, neg = item if isinstance(item, tuple) else (item, False)
            acc = self._add_access(name)
            cnt = self._add_part("Contact", negated=neg)
            self._add_wire([prev, ("NameCon", cnt, "in")])
            self._add_wire([("IdentCon", acc), ("NameCon", cnt, "operand")])
            prev = ("NameCon", cnt, "out")
        return prev

    def add_rung(self, branches, post_series=None, outputs=None):
        """
        branches: lista de ramas en paralelo; cada rama es una lista de contactos [(var, neg), ...]
                  Si hay 1 sola rama, se conecta directo sin compuerta OR.
                  Si hay >= 2 ramas, todas nacen del Powerrail y convergen en una compuerta 'O'.
        post_series: lista opcional de contactos en serie después del OR [(var, neg), ...]
        outputs: lista de bobinas [(var, 'Coil'|'SCoil'|'RCoil'), ...] conectadas en paralelo al final.
        """
        post_series = post_series or []
        outputs = outputs or []

        if len(branches) == 1:
            if len(branches[0]) == 0:
                last_out = ("Powerrail",)
            else:
                last_out = self._build_branch_series(branches[0], ("Powerrail",))
        else:
            # Múltiples ramas en paralelo desde Powerrail -> OR
            or_uid = self._add_part("O", card=len(branches))
            first_contacts = []
            branch_outs = []
            for b in branches:
                # Construir rama sin conectar todavía el primer contacto al Powerrail
                acc0 = self._add_access(b[0][0] if isinstance(b[0], tuple) else b[0])
                cnt0 = self._add_part("Contact", negated=(b[0][1] if isinstance(b[0], tuple) else False))
                self._add_wire([("IdentCon", acc0), ("NameCon", cnt0, "operand")])
                first_contacts.append(("NameCon", cnt0, "in"))
                prev = ("NameCon", cnt0, "out")
                if len(b) > 1:
                    prev = self._build_branch_series(b[1:], prev)
                branch_outs.append(prev)
            # Un solo Powerrail alimentando el primer contacto de cada rama
            self._add_wire([("Powerrail",)] + first_contacts)
            for idx, b_out in enumerate(branch_outs, start=1):
                self._add_wire([b_out, ("NameCon", or_uid, f"in{idx}")])
            last_out = ("NameCon", or_uid, "out")

        if post_series:
            last_out = self._build_branch_series(post_series, last_out)

        if outputs:
            coil_ins = []
            for out_var, out_type in outputs:
                acc = self._add_access(out_var)
                c_uid = self._add_part(out_type)
                self._add_wire([("IdentCon", acc), ("NameCon", c_uid, "operand")])
                coil_ins.append(("NameCon", c_uid, "in"))
            self._add_wire([last_out] + coil_ins)

    def add_fc_call(self, fc_name: str):
        u = self.next_uid()
        self.parts.append({"kind": "Call", "uid": u, "fc_name": fc_name})
        self._add_wire([("Powerrail",), ("NameCon", u, "en")])

    def to_compile_unit_xml(self, cu_id_base: int) -> ET.Element:
        cu = ET.Element("SW.Blocks.CompileUnit", {"ID": str(cu_id_base), "CompositionName": "CompileUnits"})
        al = ET.SubElement(cu, "AttributeList")
        ns = ET.SubElement(al, "NetworkSource")
        flg = ET.SubElement(ns, "FlgNet", {"xmlns": "http://www.siemens.com/automation/Openness/SW/NetworkSource/FlgNet/v4"})

        parts_el = ET.SubElement(flg, "Parts")
        for p in self.parts:
            if p["kind"] == "Access":
                acc = ET.SubElement(parts_el, "Access", {"Scope": p["scope"], "UId": str(p["uid"])})
                sym = ET.SubElement(acc, "Symbol")
                ET.SubElement(sym, "Component", {"Name": p["name"]})
            elif p["kind"] == "Part":
                pe = ET.SubElement(parts_el, "Part", {"Name": p["name"], "UId": str(p["uid"])})
                if p.get("card") is not None:
                    tv = ET.SubElement(pe, "TemplateValue", {"Name": "Card", "Type": "Cardinality"})
                    tv.text = str(p["card"])
                if p.get("negated"):
                    ET.SubElement(pe, "Negated", {"Name": "operand"})
            elif p["kind"] == "Call":
                ce = ET.SubElement(parts_el, "Call", {"UId": str(p["uid"])})
                ET.SubElement(ce, "CallInfo", {"Name": p["fc_name"], "BlockType": "FC"})

        wires_el = ET.SubElement(flg, "Wires")
        for w in self.wires:
            we = ET.SubElement(wires_el, "Wire", {"UId": str(w["uid"])})
            for c in w["conns"]:
                if c[0] == "Powerrail":
                    ET.SubElement(we, "Powerrail")
                elif c[0] == "IdentCon":
                    ET.SubElement(we, "IdentCon", {"UId": str(c[1])})
                elif c[0] == "NameCon":
                    ET.SubElement(we, "NameCon", {"UId": str(c[1]), "Name": c[2]})

        ET.SubElement(al, "ProgrammingLanguage").text = "LAD"

        ol = ET.SubElement(cu, "ObjectList")
        # Comment
        mt_c = ET.SubElement(ol, "MultilingualText", {"ID": str(cu_id_base + 1), "CompositionName": "Comment"})
        ol_c = ET.SubElement(mt_c, "ObjectList")
        mi_c = ET.SubElement(ol_c, "MultilingualTextItem", {"ID": str(cu_id_base + 2), "CompositionName": "Items"})
        al_c = ET.SubElement(mi_c, "AttributeList")
        ET.SubElement(al_c, "Culture").text = "en-US"
        ET.SubElement(al_c, "Text").text = self.comment
        # Title
        mt_t = ET.SubElement(ol, "MultilingualText", {"ID": str(cu_id_base + 3), "CompositionName": "Title"})
        ol_t = ET.SubElement(mt_t, "ObjectList")
        mi_t = ET.SubElement(ol_t, "MultilingualTextItem", {"ID": str(cu_id_base + 4), "CompositionName": "Items"})
        al_t = ET.SubElement(mi_t, "AttributeList")
        ET.SubElement(al_t, "Culture").text = "en-US"
        ET.SubElement(al_t, "Text").text = self.title
        return cu


def build_lad_block_xml(block_name: str, block_type: str, block_num: int, block_title: str, networks: list) -> str:
    doc = ET.Element("Document")
    ET.SubElement(doc, "Engineering", {"version": "V21"})
    btag = f"SW.Blocks.{block_type}"
    blk = ET.SubElement(doc, btag, {"ID": "0"})
    al = ET.SubElement(blk, "AttributeList")
    ET.SubElement(al, "AutoNumber").text = "true"
    ET.SubElement(al, "HeaderAuthor").text = "Simon Barrera Ruiz"
    ET.SubElement(al, "HeaderFamily").text = "BaruCourier_GEMMA"
    ET.SubElement(al, "HeaderName").text = block_name
    ET.SubElement(al, "HeaderVersion").text = "1.0"

    iface = ET.SubElement(al, "Interface")
    secs = ET.SubElement(iface, "Sections", {"xmlns": "http://www.siemens.com/automation/Openness/SW/Interface/v5"})
    if block_type == "OB":
        sec_in = ET.SubElement(secs, "Section", {"Name": "Input"})
        ET.SubElement(sec_in, "Member", {"Name": "Initial_Call", "Datatype": "Bool", "Accessibility": "Public", "Informative": "true"})
        ET.SubElement(sec_in, "Member", {"Name": "Remanence", "Datatype": "Bool", "Accessibility": "Public", "Informative": "true"})
        ET.SubElement(secs, "Section", {"Name": "Temp"})
        ET.SubElement(secs, "Section", {"Name": "Constant"})
    else:
        ET.SubElement(secs, "Section", {"Name": "Input"})
        ET.SubElement(secs, "Section", {"Name": "Output"})
        ET.SubElement(secs, "Section", {"Name": "InOut"})
        ET.SubElement(secs, "Section", {"Name": "Temp"})
        ET.SubElement(secs, "Section", {"Name": "Constant"})
        sec_ret = ET.SubElement(secs, "Section", {"Name": "Return"})
        ET.SubElement(sec_ret, "Member", {"Name": "Ret_Val", "Datatype": "Void", "Accessibility": "Public"})

    ET.SubElement(al, "IsIECCheckEnabled").text = "false"
    ET.SubElement(al, "MemoryLayout").text = "Optimized"
    ET.SubElement(al, "Name").text = block_name
    ET.SubElement(al, "Namespace")
    ET.SubElement(al, "Number").text = str(block_num)
    ET.SubElement(al, "ProgrammingLanguage").text = "LAD"
    if block_type == "OB":
        ET.SubElement(al, "SecondaryType").text = "ProgramCycle"
    ET.SubElement(al, "SetENOAutomatically").text = "false"

    ol = ET.SubElement(blk, "ObjectList")
    # Block comment & title
    mt_t = ET.SubElement(ol, "MultilingualText", {"ID": "1", "CompositionName": "Title"})
    ol_t = ET.SubElement(mt_t, "ObjectList")
    mi_t = ET.SubElement(ol_t, "MultilingualTextItem", {"ID": "2", "CompositionName": "Items"})
    al_t = ET.SubElement(mi_t, "AttributeList")
    ET.SubElement(al_t, "Culture").text = "en-US"
    ET.SubElement(al_t, "Text").text = block_title

    cu_id = 3
    for net in networks:
        ol.append(net.to_compile_unit_xml(cu_id))
        cu_id += 5

    raw = ET.tostring(doc, encoding="utf-8")
    return minidom.parseString(raw).toprettyxml(indent="  ", encoding="utf-8").decode("utf-8")


# ==============================================================================
# 3. CONSTRUCCIÓN DE LOS 4 BLOQUES LADDER + OB1 + BLOQUE AUXILIAR TIMERS/CTU
# ==============================================================================
def build_fc1_seguridad():
    nets = []

    # Red 1: Inicializacion Seguridad
    n = LadNet("Red 1: Inicializacion etapa normal de seguridad (E_SEG0)",
               "Activa E_SEG0 en el arranque si D1 y D2 no estan activos y la seta NC esta cerrada.")
    n.add_rung([[("M_E_SEG0", True), ("M_E_D1", True), ("M_E_D2", True), ("S_EMERG", False)]],
               outputs=[("M_E_SEG0", "SCoil")])
    nets.append(n)

    # Red 2: D1 - Parada de Emergencia (S_EMERG NC abierto = 0)
    n = LadNet("Red 2: Estado GEMMA D1 - Parada de Emergencia",
               "Al abrirse la seta de emergencia NC (I1.1=0), activa D1 de inmediato y registra falla.")
    n.add_rung([[("S_EMERG", True)]],
               outputs=[("M_E_D1", "SCoil"), ("M_E_SEG0", "RCoil"), ("M_E_D2", "RCoil"), ("M_Fallo_Emerg", "SCoil")])
    nets.append(n)

    # Red 3: Transicion D1 -> D2 al desenclavar la seta de emergencia
    n = LadNet("Red 3: Transicion D1 -> D2 (Diagnostico tras liberar emergencia)",
               "Cuando se desenclava la seta de emergencia (S_EMERG=1), el sistema pasa a D2 esperando rearme.")
    n.add_rung([[("M_E_D1", False), ("S_EMERG", False)]],
               outputs=[("M_E_D2", "SCoil"), ("M_E_D1", "RCoil")])
    nets.append(n)

    # Red 4: Disparo a D2 por Falla Externa / Termico (S_FALLO NC abierto = 0)
    n = LadNet("Red 4: Estado GEMMA D2 por Falla Externa / Termico (I1.5=0)",
               "Dispara diagnostico D2 si se abre el contacto NC de fallo termico o atasco externo.")
    n.add_rung([[("M_E_SEG0", False), ("S_FALLO", True)]],
               outputs=[("M_E_D2", "SCoil"), ("M_E_SEG0", "RCoil"), ("M_Fallo_Ext", "SCoil")])
    nets.append(n)

    # Red 5: Disparo a D2 por Watchdog de Movimiento (8.0s sin confirmar sensor)
    n = LadNet("Red 5: Estado GEMMA D2 por Watchdog (Atasco o fallo de sensor > 8s)",
               "Si un actuador en produccion o homing excede 8s sin activar su final de carrera, pasa a D2.")
    n.add_rung([[("M_E_SEG0", False), ("M_T_WD_DN", False)]],
               outputs=[("M_E_D2", "SCoil"), ("M_E_SEG0", "RCoil"), ("M_Fallo_WD", "SCoil")])
    nets.append(n)

    # Red 6: Rearme Controlado D2 -> E_SEG0 y solicitud automatica de A6
    n = LadNet("Red 6: Rearme desde D2 hacia E_SEG0 + Orden automatica de Homing A6",
               "Con S_EMERG=1 y S_FALLO=1 sanos, pulsar S_REARME limpia fallos y solicita puesta en origen A6.")
    n.add_rung([[("M_E_D2", False), ("S_EMERG", False), ("S_FALLO", False), ("M_FP_Rearme", False)]],
               outputs=[("M_E_SEG0", "SCoil"), ("M_E_D2", "RCoil"),
                        ("M_Fallo_Emerg", "RCoil"), ("M_Fallo_Ext", "RCoil"), ("M_Fallo_WD", "RCoil"),
                        ("M_Req_A6", "SCoil")])
    nets.append(n)

    # Red 7: Forzado de Seguridad - Reset de Conduccion ante D1 o D2
    n = LadNet("Red 7: Forzado de seguridad sobre GRAFCET de Conduccion (G_CON)",
               "Durante D1 o D2 se desactivan todas las etapas de conduccion GEMMA.")
    n.add_rung([[("M_E_D1", False)], [("M_E_D2", False)]],
               outputs=[("M_E_A1", "RCoil"), ("M_E_F1", "RCoil"), ("M_E_A2", "RCoil"),
                        ("M_E_F5", "RCoil"), ("M_E_F4", "RCoil"), ("M_E_A6", "RCoil")])
    nets.append(n)

    # Red 8: Forzado de Seguridad - Reset de Produccion ante D1 o D2
    n = LadNet("Red 8: Forzado de seguridad sobre GRAFCET de Produccion (G_PROD)",
               "Durante D1 o D2 se resetean etapas productivas P1..P7 y se prepara P0.")
    n.add_rung([[("M_E_D1", False)], [("M_E_D2", False)]],
               outputs=[("M_E_P1", "RCoil"), ("M_E_P2", "RCoil"), ("M_E_P3", "RCoil"),
                        ("M_E_P3B", "RCoil"), ("M_E_P4A", "RCoil"), ("M_E_P4B", "RCoil"),
                        ("M_E_P5", "RCoil"), ("M_E_P6", "RCoil"), ("M_E_P7", "RCoil"),
                        ("M_E_P0", "SCoil")])
    nets.append(n)

    return build_lad_block_xml("FC1_Seguridad_GEMMA", "FC", 1,
                               "GRAFCET de Seguridad GEMMA (D1 Emergencia, D2 Diagnostico y Watchdog)", nets)


def build_fc2_conduccion():
    nets = []

    # Red 1: Flanco Positivo S_MARCHA (booleano puro LAD)
    n = LadNet("Red 1: Deteccion de flanco positivo en S_MARCHA (I0.7)",
               "Genera pulso de 1 ciclo de scan (M_FP_Marcha) al presionar S_MARCHA.")
    n.add_rung([[("S_MARCHA", False), ("M_Prev_Marcha", True)]], outputs=[("M_FP_Marcha", "Coil")])
    nets.append(n)

    n = LadNet("Red 2: Memoria previa de S_MARCHA", "Almacena estado anterior de S_MARCHA.")
    n.add_rung([[("S_MARCHA", False)]], outputs=[("M_Prev_Marcha", "Coil")])
    nets.append(n)

    # Red 3: Flanco Positivo S_REARME (booleano puro LAD)
    n = LadNet("Red 3: Deteccion de flanco positivo en S_REARME (I1.2)",
               "Genera pulso de 1 ciclo de scan (M_FP_Rearme) al presionar S_REARME.")
    n.add_rung([[("S_REARME", False), ("M_Prev_Rearme", True)]], outputs=[("M_FP_Rearme", "Coil")])
    nets.append(n)

    n = LadNet("Red 4: Memoria previa de S_REARME", "Almacena estado anterior de S_REARME.")
    n.add_rung([[("S_REARME", False)]], outputs=[("M_Prev_Rearme", "Coil")])
    nets.append(n)

    # Red 5: Condiciones Iniciales M_CI
    n = LadNet("Red 5: Verificacion de Condiciones Iniciales (M_CI)",
               "La estacion esta en estado inicial si X esta en FC_X0, Y en FC_Y0 y Z arriba (NOT FC_Z1).")
    n.add_rung([[("FC_X0", False), ("FC_Y0", False), ("FC_Z1", True)]], outputs=[("M_CI", "Coil")])
    nets.append(n)

    # Red 6: Decodificacion de Selectores de Modo (SEL_M1, SEL_M0)
    n = LadNet("Red 6: Decodificacion Modo 00 - F1 Automatico Continuo", "")
    n.add_rung([[("SEL_M1", True), ("SEL_M0", True)]], outputs=[("M_Sel_F1", "Coil")])
    nets.append(n)

    n = LadNet("Red 7: Decodificacion Modo 01 - A2 Ciclo a Ciclo", "")
    n.add_rung([[("SEL_M1", True), ("SEL_M0", False)]], outputs=[("M_Sel_A2", "Coil")])
    nets.append(n)

    n = LadNet("Red 8: Decodificacion Modo 10 - F5 Etapa a Etapa", "")
    n.add_rung([[("SEL_M1", False), ("SEL_M0", True)]], outputs=[("M_Sel_F5", "Coil")])
    nets.append(n)

    n = LadNet("Red 9: Decodificacion Modo 11 - F4 Manual sin Orden", "")
    n.add_rung([[("SEL_M1", False), ("SEL_M0", False)]], outputs=[("M_Sel_F4", "Coil")])
    nets.append(n)

    # Red 10: Entrada a A6 tras rearme D2 o arranque fuera de CI
    n = LadNet("Red 10: Activacion de A6 (Puesta automatica en estado inicial) tras D2 o fuera de origen",
               "Si viene solicitud M_Req_A6 desde D2 o el PLC arranca fuera de CI, inicia A6.")
    n.add_rung([
        [("M_E_SEG0", False), ("M_Req_A6", False)],
        [("M_E_SEG0", False), ("M_E_A1", True), ("M_E_F1", True), ("M_E_A2", True),
         ("M_E_F5", True), ("M_E_F4", True), ("M_E_A6", True), ("M_CI", True)]
    ], outputs=[("M_E_A6", "SCoil"), ("M_Req_A6", "RCoil")])
    nets.append(n)

    # Red 11: Inicializacion en A1 si esta en CI al arrancar
    n = LadNet("Red 11: Activacion de A1 (Parada en Estado Inicial) en arranque en CI", "")
    n.add_rung([[("M_E_SEG0", False), ("M_E_A1", True), ("M_E_F1", True), ("M_E_A2", True),
                 ("M_E_F5", True), ("M_E_F4", True), ("M_E_A6", True), ("M_CI", False)]],
               outputs=[("M_E_A1", "SCoil")])
    nets.append(n)

    # Red 12: Transicion A1 -> F1 (Automatico)
    n = LadNet("Red 12: Transicion A1 -> F1 (Produccion Normal Automatico)", "")
    n.add_rung([[("M_E_SEG0", False), ("M_E_A1", False), ("M_CI", False), ("M_Sel_F1", False), ("M_FP_Marcha", False)]],
               outputs=[("M_E_F1", "SCoil"), ("M_E_A1", "RCoil"), ("M_Ciclo_Fin", "RCoil")])
    nets.append(n)

    # Red 13: Transicion A1 -> A2 (Ciclo a Ciclo)
    n = LadNet("Red 13: Transicion A1 -> A2 (Modo Ciclo a Ciclo)", "")
    n.add_rung([[("M_E_SEG0", False), ("M_E_A1", False), ("M_CI", False), ("M_Sel_A2", False), ("M_FP_Marcha", False)]],
               outputs=[("M_E_A2", "SCoil"), ("M_E_A1", "RCoil"), ("M_Ciclo_Fin", "RCoil")])
    nets.append(n)

    # Red 14: Transicion A1 -> F5 (Etapa a Etapa)
    n = LadNet("Red 14: Transicion A1 -> F5 (Verificacion con Orden Etapa-Etapa)", "")
    n.add_rung([[("M_E_SEG0", False), ("M_E_A1", False), ("M_CI", False), ("M_Sel_F5", False), ("M_FP_Marcha", False)]],
               outputs=[("M_E_F5", "SCoil"), ("M_E_A1", "RCoil"), ("M_Ciclo_Fin", "RCoil")])
    nets.append(n)

    # Red 15: Transicion A1 -> F4 (Manual sin orden)
    n = LadNet("Red 15: Transicion A1 -> F4 (Verificacion sin Orden Manual)", "")
    n.add_rung([[("M_E_SEG0", False), ("M_E_A1", False), ("M_Sel_F4", False)]],
               outputs=[("M_E_F4", "SCoil"), ("M_E_A1", "RCoil"), ("M_Man_Idx1", "SCoil")])
    nets.append(n)

    # Red 16: Transicion F1 -> A2 (Solicitud de parada fin de ciclo o selector en 01)
    n = LadNet("Red 16: Transicion F1 -> A2 (Parada solicitada al final del ciclo)",
               "Al pulsar S_PARO (NC abierto) o girar selector a 01, termina el ciclo y se detiene en A1.")
    n.add_rung([[("S_PARO", True)], [("M_Sel_A2", False)]],
               post_series=[("M_E_SEG0", False), ("M_E_F1", False)],
               outputs=[("M_E_A2", "SCoil"), ("M_E_F1", "RCoil")])
    nets.append(n)

    # Red 17: Cambio en vuelo F1 -> F5 y F5 -> F1 / A2
    n = LadNet("Red 17: Transicion F1 -> F5 (Cambio a Etapa-Etapa)", "")
    n.add_rung([[("M_E_SEG0", False), ("M_E_F1", False), ("M_Sel_F5", False)]],
               outputs=[("M_E_F5", "SCoil"), ("M_E_F1", "RCoil")])
    nets.append(n)

    n = LadNet("Red 18: Transicion F5 -> F1 (Retorno a Automatico)", "")
    n.add_rung([[("M_E_SEG0", False), ("M_E_F5", False), ("M_Sel_F1", False)]],
               outputs=[("M_E_F1", "SCoil"), ("M_E_F5", "RCoil")])
    nets.append(n)

    n = LadNet("Red 19: Transicion F5 -> A2 (Parada fin de ciclo desde F5)", "")
    n.add_rung([[("S_PARO", True)], [("M_Sel_A2", False)]],
               post_series=[("M_E_SEG0", False), ("M_E_F5", False)],
               outputs=[("M_E_A2", "SCoil"), ("M_E_F5", "RCoil")])
    nets.append(n)

    # Red 20: Transicion A2 -> A1 al completar el ciclo en curso
    n = LadNet("Red 20: Transicion A2 -> A1 (Fin de ciclo alcanzado en CI)", "")
    n.add_rung([[("M_E_SEG0", False), ("M_E_A2", False), ("M_E_P0", False), ("M_Ciclo_Fin", False), ("M_CI", False)]],
               outputs=[("M_E_A1", "SCoil"), ("M_E_A2", "RCoil"), ("M_Ciclo_Fin", "RCoil")])
    nets.append(n)

    # Red 21: Transicion OBLIGATORIA F4 -> A6 (Retorno automatico al salir de Manual)
    n = LadNet("Red 21: Transicion F4 -> A6 (Retorno automatico al estado inicial al salir de Manual)",
               "Requisito obligatorio de la guia: al deseleccionar F4, entra automaticamente en A6.")
    n.add_rung([[("M_E_SEG0", False), ("M_E_F4", False), ("M_Sel_F4", True)]],
               outputs=[("M_E_A6", "SCoil"), ("M_E_F4", "RCoil"),
                        ("M_Man_Idx1", "RCoil"), ("M_Man_Idx2", "RCoil"), ("M_Man_Idx3", "RCoil"),
                        ("M_Man_Idx4", "RCoil"), ("M_Man_Idx5", "RCoil"), ("M_Man_Idx6", "RCoil"),
                        ("M_Man_Idx7", "RCoil")])
    nets.append(n)

    # Red 22: Transicion A6 -> A1 al alcanzar Condiciones Iniciales (CI)
    n = LadNet("Red 22: Transicion A6 -> A1 (Puesta en estado inicial completada)",
               "Al confirmar CI (FC_X0, FC_Y0 y Z arriba), resetea produccion a P0 y entra a A1.")
    n.add_rung([[("M_E_SEG0", False), ("M_E_A6", False), ("M_CI", False)]],
               outputs=[("M_E_A1", "SCoil"), ("M_E_A6", "RCoil"), ("M_E_P0", "SCoil"),
                        ("M_E_P1", "RCoil"), ("M_E_P2", "RCoil"), ("M_E_P3", "RCoil"),
                        ("M_E_P3B", "RCoil"), ("M_E_P4A", "RCoil"), ("M_E_P4B", "RCoil"),
                        ("M_E_P5", "RCoil"), ("M_E_P6", "RCoil"), ("M_E_P7", "RCoil")])
    nets.append(n)

    # Red 23: Habilitacion de Produccion (M_Any_Prod) y Permiso de Transicion (M_Perm_Trans)
    n = LadNet("Red 23: Habilitacion de GRAFCET Produccion (M_Any_Prod)", "")
    n.add_rung([[("M_E_F1", False)], [("M_E_A2", False)], [("M_E_F5", False)]],
               post_series=[("M_E_SEG0", False)],
               outputs=[("M_Any_Prod", "Coil")])
    nets.append(n)

    n = LadNet("Red 24: Permiso de Transicion (Libre en F1/A2; Flanco S_MARCHA en F5)",
               "En F5 Etapa-Etapa cada transicion del GRAFCET de Produccion espera un pulso de S_MARCHA.")
    n.add_rung([
        [("M_E_F1", False)],
        [("M_E_A2", False)],
        [("M_E_F5", False), ("M_FP_Marcha", False)]
    ], post_series=[("M_E_SEG0", False)], outputs=[("M_Perm_Trans", "Coil")])
    nets.append(n)

    return build_lad_block_xml("FC2_Conduccion_GEMMA", "FC", 2,
                               "GRAFCET de Conduccion y Modos de Marcha GEMMA (A1, F1, A2, F4, F5, A6)", nets)


def build_fc3_produccion():
    nets = []

    # Red 1: Inicializacion E_P0
    n = LadNet("Red 1: Inicializacion Etapa P0 (Reposo / Espera de paquete)", "")
    n.add_rung([[("M_E_P0", True), ("M_E_P1", True), ("M_E_P2", True), ("M_E_P3", True),
                 ("M_E_P3B", True), ("M_E_P4A", True), ("M_E_P4B", True), ("M_E_P5", True),
                 ("M_E_P6", True), ("M_E_P7", True)]],
               outputs=[("M_E_P0", "SCoil")])
    nets.append(n)

    # Red 2: P0 -> P1 (Deteccion de paquete en zona de induccion)
    n = LadNet("Red 2: Transicion P0 -> P1 (Deteccion paquete S_PRES en induccion)",
               "Inicia ciclo productivo al detectar paquete y contar con habilitacion GEMMA.")
    n.add_rung([[("M_Any_Prod", False), ("M_E_P0", False), ("S_PRES", False), ("M_CI", False), ("M_Perm_Trans", False)]],
               outputs=[("M_E_P1", "SCoil"), ("M_E_P0", "RCoil"), ("M_Ciclo_Fin", "RCoil")])
    nets.append(n)

    # Red 3: Memorizacion de lectura QR en P1
    n = LadNet("Red 3: Lectura optica QR en P1 - Ruta Principal (S_QR_OK = 1)", "")
    n.add_rung([[("M_E_P1", False), ("S_QR_OK", False)]], outputs=[("M_Ruta_OK", "SCoil")])
    nets.append(n)

    n = LadNet("Red 4: Lectura optica QR en P1 - Ruta Auditoria (S_QR_OK = 0)", "")
    n.add_rung([[("M_E_P1", False), ("S_QR_OK", True)]], outputs=[("M_Ruta_OK", "RCoil")])
    nets.append(n)

    # Red 5: P1 -> P2 (Fin tiempo escaneo 1.0s -> Descenso Z)
    n = LadNet("Red 5: Transicion P1 -> P2 (Fin escaneo QR 1.0s -> Descenso Z para toma)", "")
    n.add_rung([[("M_Any_Prod", False), ("M_E_P1", False), ("M_T_Scan_DN", False), ("M_Perm_Trans", False)]],
               outputs=[("M_E_P2", "SCoil"), ("M_E_P1", "RCoil")])
    nets.append(n)

    # Red 6: P2 -> P3 (Confirmacion Z abajo FC_Z1 -> Sujecion pinza)
    n = LadNet("Red 6: Transicion P2 -> P3 (Confirmacion Z abajo FC_Z1 -> Activar Pinza)", "")
    n.add_rung([[("M_Any_Prod", False), ("M_E_P2", False), ("FC_Z1", False), ("M_Perm_Trans", False)]],
               outputs=[("M_E_P3", "SCoil"), ("M_E_P2", "RCoil")])
    nets.append(n)

    # Red 7: P3 -> P3B (Fin tiempo sujecion 0.6s -> Ascenso Z con paquete)
    n = LadNet("Red 7: Transicion P3 -> P3B (Sujecion confirmada 0.6s -> Ascenso seguro Z)", "")
    n.add_rung([[("M_Any_Prod", False), ("M_E_P3", False), ("M_T_Grip_DN", False), ("M_Perm_Trans", False)]],
               outputs=[("M_E_P3B", "SCoil"), ("M_E_P3", "RCoil")])
    nets.append(n)

    # Red 8: Divergencia en O -> Rama A (QR Valido -> Estiba Destino X1, Y1)
    n = LadNet("Red 8: Divergencia P3B -> P4A (QR Valido: Traslado XY hacia Estiba Destino X1,Y1)", "")
    n.add_rung([[("M_Any_Prod", False), ("M_E_P3B", False), ("FC_Z1", True), ("M_Ruta_OK", False), ("M_Perm_Trans", False)]],
               outputs=[("M_E_P4A", "SCoil"), ("M_E_P3B", "RCoil")])
    nets.append(n)

    # Red 9: Divergencia en O -> Rama B (QR Ilegible -> Canastilla Auditoria X0, Y1)
    n = LadNet("Red 9: Divergencia P3B -> P4B (QR Ilegible: Traslado hacia Auditoria X0,Y1)", "")
    n.add_rung([[("M_Any_Prod", False), ("M_E_P3B", False), ("FC_Z1", True), ("M_Ruta_OK", True), ("M_Perm_Trans", False)]],
               outputs=[("M_E_P4B", "SCoil"), ("M_E_P3B", "RCoil")])
    nets.append(n)

    # Red 10: Convergencia en O -> P5 (Llegada a coordenadas destino -> Descenso Z deposito)
    n = LadNet("Red 10: Convergencia P4A/P4B -> P5 (Posicion destino alcanzada -> Descenso Z deposito)",
               "Al confirmar (FC_X1 & FC_Y1) en P4A o (FC_X0 & FC_Y1) en P4B, baja Z para depositar.")
    n.add_rung([
        [("M_E_P4A", False), ("FC_X1", False), ("FC_Y1", False)],
        [("M_E_P4B", False), ("FC_X0", False), ("FC_Y1", False)]
    ], post_series=[("M_Any_Prod", False), ("M_Perm_Trans", False)],
       outputs=[("M_E_P5", "SCoil"), ("M_E_P4A", "RCoil"), ("M_E_P4B", "RCoil")])
    nets.append(n)

    # Red 11: P5 -> P6 (Confirmacion sensorial de deposito P3 mediante FC_Z1)
    n = LadNet("Red 11: Transicion P5 -> P6 (Confirmacion sensorial de deposito P3 via FC_Z1)",
               "Mitiga la causa raiz P3 de BaruCourier: solo libera la bolsa tras confirmar FC_Z1 en estiba.")
    n.add_rung([[("M_Any_Prod", False), ("M_E_P5", False), ("FC_Z1", False), ("M_Perm_Trans", False)]],
               outputs=[("M_E_P6", "SCoil"), ("M_E_P5", "RCoil")])
    nets.append(n)

    # Red 12: P6 -> P7 (Fin liberacion 0.5s y Z arriba -> Retorno XY al origen)
    n = LadNet("Red 12: Transicion P6 -> P7 (Bolsa liberada y Z arriba -> Retorno al origen X0,Y0)", "")
    n.add_rung([[("M_Any_Prod", False), ("M_E_P6", False), ("M_T_Rel_DN", False), ("FC_Z1", True), ("M_Perm_Trans", False)]],
               outputs=[("M_E_P7", "SCoil"), ("M_E_P6", "RCoil")])
    nets.append(n)

    # Red 13: P7 -> P0 (Origen X0, Y0 alcanzado -> Ciclo completo)
    n = LadNet("Red 13: Transicion P7 -> P0 (Retorno a X0,Y0 completado -> Bandera Fin de Ciclo)", "")
    n.add_rung([[("M_Any_Prod", False), ("M_E_P7", False), ("FC_X0", False), ("FC_Y0", False), ("M_Perm_Trans", False)]],
               outputs=[("M_E_P0", "SCoil"), ("M_E_P7", "RCoil"), ("M_Ciclo_Fin", "SCoil")])
    nets.append(n)

    # Red 14: Senal de Movimiento Activo para el Watchdog (8s) en F1/A2/A6
    n = LadNet("Red 14: Habilitacion de Watchdog de movimiento (M_Mov_Activo)",
               "Supervisa que los desplazamientos en P2, P3B, P4A, P4B, P5, P7 y A6 no excedan 8 segundos.")
    n.add_rung([
        [("M_E_P2", False)], [("M_E_P3B", False)], [("M_E_P4A", False)],
        [("M_E_P4B", False)], [("M_E_P5", False)], [("M_E_P7", False)],
        [("M_E_A6", False)]
    ], post_series=[("M_E_SEG0", False), ("M_E_F5", True)], outputs=[("M_Mov_Activo", "Coil")])
    nets.append(n)

    return build_lad_block_xml("FC3_Grafcet_Produccion", "FC", 3,
                               "GRAFCET de Produccion BaruCourier XY (Induccion, QR, Toma, Traslado XY, Deposito P3)", nets)


def build_fc4_salidas_manual():
    nets = []

    # Red 1: Pulso de cambio de actuador en modo Manual F4 (usando S_REARME)
    n = LadNet("Red 1: Pulso selector de actuador en Modo Manual F4 (S_REARME)",
               "En F4, cada pulsacion de S_REARME rota al siguiente actuador (1..7).")
    n.add_rung([[("M_E_SEG0", False), ("M_E_F4", False), ("M_FP_Rearme", False)]],
               outputs=[("M_Man_Step", "Coil")])
    nets.append(n)

    # Redes 2..8: Anillo rotativo de 7 actuadores manuales en F4 (usando evaluacion ordenada inversa para 1 paso/scan)
    ring_pairs = [
        ("M_Man_Idx7", "M_Man_Idx1", "Actuador 7 -> 1 (X+)"),
        ("M_Man_Idx6", "M_Man_Idx7", "Actuador 6 -> 7 (Induccion)"),
        ("M_Man_Idx5", "M_Man_Idx6", "Actuador 5 -> 6 (Pinza)"),
        ("M_Man_Idx4", "M_Man_Idx5", "Actuador 4 -> 5 (Cilindro Z)"),
        ("M_Man_Idx3", "M_Man_Idx4", "Actuador 3 -> 4 (Y-)"),
        ("M_Man_Idx2", "M_Man_Idx3", "Actuador 2 -> 3 (Y+)"),
        ("M_Man_Idx1", "M_Man_Idx2", "Actuador 1 -> 2 (X-)"),
    ]
    # Para que un solo pulso avance exactamente 1 paso, reseteamos M_Man_Step en la misma red!
    for idx_i, (cur_m, nxt_m, desc) in enumerate(ring_pairs, start=2):
        n = LadNet(f"Red {idx_i}: Anillo Manual F4 ({desc})", "")
        n.add_rung([[("M_Man_Step", False), (cur_m, False)]],
                   outputs=[(nxt_m, "SCoil"), (cur_m, "RCoil"), ("M_Man_Step", "RCoil")])
        nets.append(n)

    # Redes 9..15: Comandos JOG manuales con S_MARCHA en F4
    jogs = [
        ("M_Man_Idx1", "M_Man_Jog_XPos", "JOG X+"),
        ("M_Man_Idx2", "M_Man_Jog_XNeg", "JOG X-"),
        ("M_Man_Idx3", "M_Man_Jog_YPos", "JOG Y+"),
        ("M_Man_Idx4", "M_Man_Jog_YNeg", "JOG Y-"),
        ("M_Man_Idx5", "M_Man_Jog_Z", "JOG Cilindro Z"),
        ("M_Man_Idx6", "M_Man_Jog_Grip", "JOG Pinza/Ventosa"),
        ("M_Man_Idx7", "M_Man_Jog_Ind", "JOG Tope Induccion"),
    ]
    for k, (idx_m, jog_m, desc) in enumerate(jogs, start=9):
        n = LadNet(f"Red {k}: Habilitacion comando manual {desc}", "")
        n.add_rung([[("M_E_SEG0", False), ("M_E_F4", False), (idx_m, False), ("S_MARCHA", False)]],
                   outputs=[(jog_m, "Coil")])
        nets.append(n)

    # Red 16: Salida Q0.0 KM_X_POS (enclavada con Q0.1 y limitada por FC_X1)
    n = LadNet("Red 16: Salida %Q0.0 KM_X_POS (Motor Eje X Avance X+)",
               "Activa X+ en P4A o Manual F4, protegida por FC_X1 y enclavamiento contra KM_X_NEG.")
    n.add_rung([[("M_E_P4A", False)], [("M_Man_Jog_XPos", False)]],
               post_series=[("M_E_SEG0", False), ("FC_X1", True), ("KM_X_NEG", True)],
               outputs=[("KM_X_POS", "Coil")])
    nets.append(n)

    # Red 17: Salida Q0.1 KM_X_NEG (enclavada con Q0.0 y limitada por FC_X0; en A6 espera Z arriba)
    n = LadNet("Red 17: Salida %Q0.1 KM_X_NEG (Motor Eje X Retorno X-)",
               "Activa X- en P7, Homing A6 (con Z arriba) o Manual F4, protegida por FC_X0.")
    n.add_rung([
        [("M_E_P7", False)],
        [("M_E_A6", False), ("FC_Z1", True)],
        [("M_Man_Jog_XNeg", False)]
    ], post_series=[("M_E_SEG0", False), ("FC_X0", True), ("KM_X_POS", True)],
       outputs=[("KM_X_NEG", "Coil")])
    nets.append(n)

    # Red 18: Salida Q0.2 KM_Y_POS (enclavada con Q0.3 y limitada por FC_Y1)
    n = LadNet("Red 18: Salida %Q0.2 KM_Y_POS (Motor Eje Y Avance Y+)",
               "Activa Y+ en P4A, P4B o Manual F4, protegida por FC_Y1 y enclavamiento contra KM_Y_NEG.")
    n.add_rung([[("M_E_P4A", False)], [("M_E_P4B", False)], [("M_Man_Jog_YPos", False)]],
               post_series=[("M_E_SEG0", False), ("FC_Y1", True), ("KM_Y_NEG", True)],
               outputs=[("KM_Y_POS", "Coil")])
    nets.append(n)

    # Red 19: Salida Q0.3 KM_Y_NEG (enclavada con Q0.2 y limitada por FC_Y0; en A6 espera Z arriba)
    n = LadNet("Red 19: Salida %Q0.3 KM_Y_NEG (Motor Eje Y Retorno Y-)",
               "Activa Y- en P7, Homing A6 (con Z arriba) o Manual F4, protegida por FC_Y0.")
    n.add_rung([
        [("M_E_P7", False)],
        [("M_E_A6", False), ("FC_Z1", True)],
        [("M_Man_Jog_YNeg", False)]
    ], post_series=[("M_E_SEG0", False), ("FC_Y0", True), ("KM_Y_POS", True)],
       outputs=[("KM_Y_NEG", "Coil")])
    nets.append(n)

    # Red 20: Salida Q0.4 EV_Z (Cilindro Z descenso - actua en toma P2/P3 y en deposito P5)
    n = LadNet("Red 20: Salida %Q0.4 EV_Z (Cilindro Neumatico Z - Descenso Cabezal)",
               "Interactua 2 veces por ciclo: toma en induccion (P2-P3) y deposito en estiba (P5).")
    n.add_rung([[("M_E_P2", False)], [("M_E_P3", False)], [("M_E_P5", False)], [("M_Man_Jog_Z", False)]],
               post_series=[("M_E_SEG0", False)],
               outputs=[("EV_Z", "Coil")])
    nets.append(n)

    # Red 21: Salida Q0.5 EV_GRIP (Pinza / Ventosa de sujecion de bolsa)
    n = LadNet("Red 21: Salida %Q0.5 EV_GRIP (Pinza / Ventosa de Sujecion de Bolsa)",
               "Mantiene sujecion firme durante toma, ascenso, traslado XY y descenso en destino.")
    n.add_rung([
        [("M_E_P3", False)], [("M_E_P3B", False)], [("M_E_P4A", False)],
        [("M_E_P4B", False)], [("M_E_P5", False)], [("M_Man_Jog_Grip", False)]
    ], post_series=[("M_E_SEG0", False)],
       outputs=[("EV_GRIP", "Coil")])
    nets.append(n)

    # Red 22: Salida Q0.6 EV_IND (Cilindro / Tope Singulador de Induccion)
    n = LadNet("Red 22: Salida %Q0.6 EV_IND (Cilindro Tope / Singulador de Induccion)",
               "Retiene y posiciona la bolsa durante lectura QR y toma (P1..P3).")
    n.add_rung([[("M_E_P1", False)], [("M_E_P2", False)], [("M_E_P3", False)], [("M_Man_Jog_Ind", False)]],
               post_series=[("M_E_SEG0", False)],
               outputs=[("EV_IND", "Coil")])
    nets.append(n)

    # Red 23: Salida Q0.7 H_VERDE (Piloto Verde - A1 Listo / F1 Produccion / A2)
    n = LadNet("Red 23: Salida %Q0.7 H_VERDE (Piloto Verde - Sistema Listo / Produccion)", "")
    n.add_rung([[("M_E_A1", False)], [("M_E_F1", False)], [("M_E_A2", False)]],
               post_series=[("M_E_SEG0", False)],
               outputs=[("H_VERDE", "Coil")])
    nets.append(n)

    # Red 24: Salida Q1.0 H_ROJO (Piloto Rojo - Emergencia D1 / Falla D2)
    n = LadNet("Red 24: Salida %Q1.0 H_ROJO (Piloto Rojo - Parada Emergencia D1 / Falla D2)", "")
    n.add_rung([[("M_E_D1", False)], [("M_E_D2", False)]],
               outputs=[("H_ROJO", "Coil")])
    nets.append(n)

    # Red 25: Salida Q1.1 H_AMBAR (Piloto Ambar - Modos F4/F5/A6/Diagnostico D2/Auditoria QR)
    n = LadNet("Red 25: Salida %Q1.1 H_AMBAR (Piloto Ambar - F4, F5, A6, Diagnostico D2 o Auditoria)", "")
    n.add_rung([
        [("M_E_F4", False)], [("M_E_F5", False)], [("M_E_A6", False)],
        [("M_E_D2", False)], [("M_E_P4B", False)]
    ], outputs=[("H_AMBAR", "Coil")])
    nets.append(n)

    return build_lad_block_xml("FC4_Salidas_Y_Manual", "FC", 4,
                               "Selector Manual F4, Enclavamientos y Asignacion de Salidas Q0.0..Q1.1", nets)


def build_ob1_main():
    nets = []
    calls = [
        ("FC1_Seguridad_GEMMA", "Red 1: Ejecutar GRAFCET de Seguridad (D1 / D2)"),
        ("FC2_Conduccion_GEMMA", "Red 2: Ejecutar GRAFCET de Conduccion GEMMA (A1, F1, A2, F4, F5, A6)"),
        ("FC5_Timers_Diag", "Red 3: Ejecutar Temporizadores IEC (TON), Watchdog y Contadores"),
        ("FC3_Grafcet_Produccion", "Red 4: Ejecutar GRAFCET de Produccion BaruCourier XY"),
        ("FC4_Salidas_Y_Manual", "Red 5: Ejecutar Modo Manual F4 y Asignacion Segura de Salidas"),
    ]
    for fc_name, title in calls:
        n = LadNet(title, f"Invoca el bloque {fc_name} en cada ciclo de scan del S7-1200.")
        n.add_fc_call(fc_name)
        nets.append(n)
    return build_lad_block_xml("Main", "OB", 1,
                               "OB1 Principal - Control Secuencial GRAFCET + GEMMA BaruCourier XY", nets)


def build_timers_scl():
    return """DATA_BLOCK "DB_Timers_BaruCourier"
{ S7_Optimized_Access := 'TRUE' }
VERSION : 0.1
NON_RETAIN
   STRUCT
      T_Scan {InstructionName := 'TON_TIME'; LibVersion := '1.0'} : TON_TIME;
      T_Grip {InstructionName := 'TON_TIME'; LibVersion := '1.0'} : TON_TIME;
      T_Rel {InstructionName := 'TON_TIME'; LibVersion := '1.0'} : TON_TIME;
      T_Watchdog {InstructionName := 'TON_TIME'; LibVersion := '1.0'} : TON_TIME;
      Prev_P6 : Bool;
   END_STRUCT;
BEGIN
END_DATA_BLOCK

FUNCTION "FC5_Timers_Diag" : Void
{ S7_Optimized_Access := 'TRUE' }
VERSION : 0.1
BEGIN
    // 1. Temporizadores IEC del GRAFCET de Produccion
    "DB_Timers_BaruCourier".T_Scan(IN := "M_E_P1", PT := T#1S, Q => "M_T_Scan_DN");
    "DB_Timers_BaruCourier".T_Grip(IN := "M_E_P3", PT := T#600MS, Q => "M_T_Grip_DN");
    "DB_Timers_BaruCourier".T_Rel(IN := "M_E_P6", PT := T#500MS, Q => "M_T_Rel_DN");

    // 2. Temporizador Watchdog de Seguridad (8 segundos max por movimiento)
    "DB_Timers_BaruCourier".T_Watchdog(IN := "M_Mov_Activo", PT := T#8S, Q => "M_T_WD_DN");

    // 3. Codigo numerico de Diagnostico D2 en %MW20
    IF "M_Fallo_Emerg" THEN
        "MW_Codigo_Fallo" := 1;
    ELSIF "M_Fallo_Ext" THEN
        "MW_Codigo_Fallo" := 2;
    ELSIF "M_Fallo_WD" THEN
        "MW_Codigo_Fallo" := 3;
    ELSE
        "MW_Codigo_Fallo" := 0;
    END_IF;

    // 4. Indice numerico de actuador en Modo Manual F4 (%MW22)
    IF "M_Man_Idx1" THEN "MW_Actuador_Man" := 1;
    ELSIF "M_Man_Idx2" THEN "MW_Actuador_Man" := 2;
    ELSIF "M_Man_Idx3" THEN "MW_Actuador_Man" := 3;
    ELSIF "M_Man_Idx4" THEN "MW_Actuador_Man" := 4;
    ELSIF "M_Man_Idx5" THEN "MW_Actuador_Man" := 5;
    ELSIF "M_Man_Idx6" THEN "MW_Actuador_Man" := 6;
    ELSIF "M_Man_Idx7" THEN "MW_Actuador_Man" := 7;
    ELSE "MW_Actuador_Man" := 0;
    END_IF;

    // 5. Contadores de paquetes clasificados al confirmar deposito en P6
    IF "M_E_P6" AND NOT "DB_Timers_BaruCourier".Prev_P6 THEN
        IF "M_Ruta_OK" THEN
            "MW_Cont_OK" := "MW_Cont_OK" + 1;
        ELSE
            "MW_Cont_Auditoria" := "MW_Cont_Auditoria" + 1;
        END_IF;
    END_IF;
    "DB_Timers_BaruCourier".Prev_P6 := "M_E_P6";
END_FUNCTION
"""


def main():
    files = {
        "FC1_Seguridad_GEMMA.xml": build_fc1_seguridad(),
        "FC2_Conduccion_GEMMA.xml": build_fc2_conduccion(),
        "FC3_Grafcet_Produccion.xml": build_fc3_produccion(),
        "FC4_Salidas_Y_Manual.xml": build_fc4_salidas_manual(),
        "Main.xml": build_ob1_main(),
        "FC5_Timers_Diag.scl": build_timers_scl(),
    }
    for fname, content in files.items():
        p = os.path.join(OUT_DIR, fname)
        with open(p, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"Generado: {p} ({len(content)} bytes)")

    csv_path = os.path.join(OUT_DIR, "PLC_Tags_Manifest.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Name", "DataType", "Address", "Comment"])
        for row in PLC_TAGS:
            w.writerow(row)
    print(f"Generado: {csv_path} ({len(PLC_TAGS)} tags)")


if __name__ == "__main__":
    main()
