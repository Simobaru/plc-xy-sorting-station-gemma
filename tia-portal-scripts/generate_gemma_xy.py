# -*- coding: utf-8 -*-
"""
generate_gemma_xy.py
Genera los fuentes SimaticML V21 (PLC_Tags_GEMMA_XY.csv, FC1_Timers_GEMMA.scl y Main.xml)
para el proyecto completo GEMMA + GRAFCET Temporizado + Trayectoria Dual (Cuadrado / Diagonal 45°)
+ Piston Neumatico V1 en PLC 9 (CPU 1214C AC/DC/Rly, 172.16.49.185).
"""
import os
import csv
import xml.etree.ElementTree as ET
from xml.dom import minidom

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "Sources_GEMMA_XY")
os.makedirs(OUT_DIR, exist_ok=True)

PLC_TAGS_GEMMA_XY = [
    # Inputs
    ("FC_X0", "Bool", "%I0.0", "Limit Switch Xmin (Cinta Azul)"),
    ("FC_X1", "Bool", "%I0.1", "Limit Switch Xmax (Cinta Verde)"),
    ("FC_Y0", "Bool", "%I0.2", "Limit Switch Ymin (Cinta Naranja)"),
    ("FC_Y1", "Bool", "%I0.3", "Limit Switch Ymax (Cinta Amarilla)"),
    ("SEL_DIAGONAL", "Bool", "%I0.6", "Boton Rojo Start/stop-2 (NC: 0=Dispara Parada de Emergencia D1/D2)"),
    ("S_MARCHA", "Bool", "%I0.7", "Boton Negro Start/stop-1 (NA: Start Cuadrado / Avance F5 / Piston F4)"),
    ("S_PARO_REARME", "Bool", "%I1.0", "Boton Rojo Start/stop-1 (NC: 0=Paro Fin de Ciclo A2 / Rearme D2->A6)"),
    ("S_EMERG", "Bool", "%I1.1", "Boton Negro Start/stop-2 (NA: Start Diagonal 45 grados)"),
    ("SEL_M0", "Bool", "%I1.3", "Interruptor-1 Bit 0 Modo GEMMA"),
    ("SEL_M1", "Bool", "%I1.4", "Interruptor-2 Bit 1 Modo GEMMA"),

    # Outputs
    ("KM_X_POS", "Bool", "%Q0.0", "Motor X Derecha (K2x)"),
    ("KM_X_NEG", "Bool", "%Q0.1", "Motor X Izquierda (K1x)"),
    ("KM_Y_POS", "Bool", "%Q0.2", "Motor Y Arriba (K2y)"),
    ("KM_Y_NEG", "Bool", "%Q0.3", "Motor Y Abajo (K1y)"),
    ("EV_PISTON", "Bool", "%Q0.4", "Electrovalvula V1 Bobina 14 Saca Piston"),
    ("EV_PISTON_IN", "Bool", "%Q0.5", "Electrovalvula V1 Bobina 12 Retorno Piston"),
    ("H_VERDE", "Bool", "%Q0.7", "Torreta Luz Verde (A1 / F1 Automatico)"),
    ("H_ROJO", "Bool", "%Q1.0", "Torreta Luz Roja (D1 / D2 Emergencia o Watchdog)"),
    ("H_AMBAR", "Bool", "%Q1.1", "Torreta Luz Amarilla (Pausa / A2 / F5 / F4 / A6)"),

    # Internal Marks
    ("M_MODO_F1", "Bool", "%M0.0", "Modo 00: F1 Automatico Continuo"),
    ("M_MODO_A2", "Bool", "%M0.1", "Modo 01 (SEL_M0=1, SEL_M1=0): A2 Ciclo a Ciclo"),
    ("M_MODO_F5", "Bool", "%M0.2", "Modo 10 (SEL_M0=0, SEL_M1=1): F5 Etapa a Etapa"),
    ("M_MODO_F4", "Bool", "%M0.3", "Modo 11 (SEL_M0=1, SEL_M1=1): F4 Manual"),
    ("M_PREV_F4", "Bool", "%M0.4", "Memoria previa de F4 para disparar A6 al salir de F4"),
    ("M_ESTADO_D", "Bool", "%M0.5", "Estado GEMMA D1/D2: Emergencia o Falla Watchdog activa"),
    ("M_ESTADO_A6", "Bool", "%M0.6", "Estado GEMMA A6: Retorno automatico al origen (Xmin, Ymin)"),
    ("M_PARO_FIN_CICLO", "Bool", "%M0.7", "Memoria A2: Parada solicitada al terminar el ciclo actual"),

    ("M_FP_MARCHA", "Bool", "%M1.0", "Flanco positivo de S_MARCHA"),
    ("M_PREV_MARCHA", "Bool", "%M1.1", "Estado anterior de S_MARCHA"),
    ("M_PERM_AVANCE", "Bool", "%M1.2", "Permiso de transicion (1 en F1/A2, o pulso M_FP_MARCHA en F5)"),
    ("M_T_EST_IN", "Bool", "%M1.3", "Entrada habilitacion temporizador de estacion/piston (1.5s)"),
    ("M_T_EST_DN", "Bool", "%M1.4", "Fin temporizador de estacion/piston (1.5s)"),
    ("M_T_PAUSA_IN", "Bool", "%M1.5", "Entrada temporizador de pausa entre ciclos en F1 (2.0s)"),
    ("M_T_PAUSA_DN", "Bool", "%M1.6", "Fin temporizador de pausa entre ciclos (2.0s)"),
    ("M_T_WD_IN", "Bool", "%M1.7", "Entrada temporizador Watchdog de movimiento (12.0s)"),
    ("M_T_WD_DN", "Bool", "%M2.0", "Fin temporizador Watchdog (12.0s -> dispara D2)"),

    ("E0_REPOSO", "Bool", "%M3.0", "Etapa 0: Reposo en A1 esperando S_MARCHA"),
    ("E1_HOMING", "Bool", "%M3.1", "Etapa 1: Homing inicial a (Xmin, Ymin)"),
    ("E2_PISTON_INI", "Bool", "%M3.2", "Memoria Receta Trayectoria (0=Cuadrado, 1=Diagonal 45 grados)"),
    ("E3A_DERECHA", "Bool", "%M3.3", "Etapa 3A (Cuadrado): Avance X+ hasta FC_X1"),
    ("E4A_PISTON_ESQ1", "Bool", "%M3.4", "Etapa 4A (Cuadrado): Acciona Piston V1 en (Xmax, Ymin) (1.5s)"),
    ("E5A_ARRIBA", "Bool", "%M3.5", "Etapa 5A (Cuadrado): Avance Y+ hasta FC_Y1"),
    ("E3B_DIAG_IDA", "Bool", "%M3.6", "Etapa 3B (Diagonal 45): Avance simultaneo X+ y Y+ hasta (FC_X1 y FC_Y1)"),
    ("E6_PISTON_DEST", "Bool", "%M3.7", "Etapa 6: Acciona Piston V1 en esquina destino (Xmax, Ymax) (1.5s)"),
    ("E7A_IZQUIERDA", "Bool", "%M4.0", "Etapa 7A (Cuadrado): Retorno X- hasta FC_X0"),
    ("E8A_ABAJO", "Bool", "%M4.1", "Etapa 8A (Cuadrado): Retorno Y- hasta FC_Y0"),
    ("E7B_DIAG_VUELTA", "Bool", "%M4.2", "Etapa 7B (Diagonal 45): Retorno simultaneo X- y Y- hasta (FC_X0 y FC_Y0)"),
    ("E9_EVAL_CICLO", "Bool", "%M4.3", "Etapa 9: Pausa entre ciclos (1.5s en F1) o parada en A2"),
    ("M_STEP_LOCK", "Bool", "%M4.4", "Bloqueo de 1 scan para evitar cascada de transiciones en el mismo ciclo"),
    ("E4B_METE_ESQ1", "Bool", "%M4.5", "Etapa 4B: Mete Piston V1 en esquina 1 (Xmax, Ymin)"),
    ("E6B_METE_DEST", "Bool", "%M4.6", "Etapa 6B: Mete Piston V1 en esquina 2 (Xmax, Ymax)"),
    ("E7C_PISTON_ESQ3", "Bool", "%M4.7", "Etapa 7C: Saca Piston V1 en esquina 3 (Xmin, Ymax)"),
    ("E7D_METE_ESQ3", "Bool", "%M5.0", "Etapa 7D: Mete Piston V1 en esquina 3 (Xmin, Ymax)"),
    ("M_RUTA_DIAG", "Bool", "%M5.1", "Memoria Receta (0=Cuadrado, 1=Diagonal 45)"),

    ("MW_CONT_CICLOS", "Int", "%MW20", "Contador de ciclos completados"),
]


class LadNet:
    """Constructor de redes Ladder (SimaticML FlgNet/v4 para TIA Portal V21)."""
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
        post_series = post_series or []
        outputs = outputs or []

        if len(branches) == 1:
            if len(branches[0]) == 0:
                last_out = ("Powerrail",)
            else:
                last_out = self._build_branch_series(branches[0], ("Powerrail",))
        else:
            or_uid = self._add_part("O", card=len(branches))
            first_contacts = []
            branch_outs = []
            for b in branches:
                acc0 = self._add_access(b[0][0] if isinstance(b[0], tuple) else b[0])
                cnt0 = self._add_part("Contact", negated=(b[0][1] if isinstance(b[0], tuple) else False))
                self._add_wire([("IdentCon", acc0), ("NameCon", cnt0, "operand")])
                first_contacts.append(("NameCon", cnt0, "in"))
                prev = ("NameCon", cnt0, "out")
                if len(b) > 1:
                    prev = self._build_branch_series(b[1:], prev)
                branch_outs.append(prev)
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
        mt_c = ET.SubElement(ol, "MultilingualText", {"ID": str(cu_id_base + 1), "CompositionName": "Comment"})
        ol_c = ET.SubElement(mt_c, "ObjectList")
        mi_c = ET.SubElement(ol_c, "MultilingualTextItem", {"ID": str(cu_id_base + 2), "CompositionName": "Items"})
        al_c = ET.SubElement(mi_c, "AttributeList")
        ET.SubElement(al_c, "Culture").text = "en-US"
        ET.SubElement(al_c, "Text").text = self.comment

        mt_t = ET.SubElement(ol, "MultilingualText", {"ID": str(cu_id_base + 3), "CompositionName": "Title"})
        ol_t = ET.SubElement(mt_t, "ObjectList")
        mi_t = ET.SubElement(ol_t, "MultilingualTextItem", {"ID": str(cu_id_base + 4), "CompositionName": "Items"})
        al_t = ET.SubElement(mi_t, "AttributeList")
        ET.SubElement(al_t, "Culture").text = "en-US"
        ET.SubElement(al_t, "Text").text = self.title
        return cu


ALL_STAGES = [
    "E0_REPOSO",
    "E1_HOMING",
    "E3A_DERECHA",
    "E4A_PISTON_ESQ1",
    "E4B_METE_ESQ1",
    "E5A_ARRIBA",
    "E3B_DIAG_IDA",
    "E6_PISTON_DEST",
    "E6B_METE_DEST",
    "E7A_IZQUIERDA",
    "E7C_PISTON_ESQ3",
    "E7D_METE_ESQ3",
    "E8A_ABAJO",
    "E7B_DIAG_VUELTA",
    "E9_EVAL_CICLO",
]


def build_scl_timers() -> str:
    return '''DATA_BLOCK "DB_Timers_XY"
{ S7_Optimized_Access := 'TRUE' }
VERSION : 0.1
NON_RETAIN
   STRUCT
      TON_Estacion {InstructionName := 'TON_TIME'; LibVersion := '1.0'} : TON_TIME;
      TON_PausaCiclo {InstructionName := 'TON_TIME'; LibVersion := '1.0'} : TON_TIME;
      TON_Watchdog {InstructionName := 'TON_TIME'; LibVersion := '1.0'} : TON_TIME;
      Prev_E9 : Bool;
   END_STRUCT;
BEGIN
END_DATA_BLOCK

FUNCTION "FC1_Timers_GEMMA" : Void
{ S7_Optimized_Access := 'TRUE' }
VERSION : 0.1
BEGIN
    // Temporizadores IEC: 1.0s saca piston, 0.8s mete piston (reutiliza TON_Watchdog), 1.5s pausa entre ciclos
    "DB_Timers_XY".TON_Estacion(IN := "M_T_EST_IN", PT := T#1000MS, Q => "M_T_EST_DN");
    "DB_Timers_XY".TON_PausaCiclo(IN := "M_T_PAUSA_IN", PT := T#1500MS, Q => "M_T_PAUSA_DN");
    "DB_Timers_XY".TON_Watchdog(IN := "M_T_WD_IN", PT := T#800MS, Q => "M_T_WD_DN");

    // Contador de ciclos completados (flanco positivo de E9_EVAL_CICLO)
    IF "E9_EVAL_CICLO" AND NOT "DB_Timers_XY".Prev_E9 THEN
        "MW_CONT_CICLOS" := "MW_CONT_CICLOS" + 1;
    END_IF;
    "DB_Timers_XY".Prev_E9 := "E9_EVAL_CICLO";
END_FUNCTION
'''


def build_ob1_gemma_xy_xml() -> str:
    nets = []

    # 1. Desbloquear M_STEP_LOCK al inicio del scan
    n = LadNet("Red 1: Desbloqueo de transicion por ciclo de scan (M_STEP_LOCK)",
               "Garantiza que avance maximo una etapa GRAFCET por cada ciclo de scan del PLC.")
    n.add_rung([[("M_STEP_LOCK", False)]], outputs=[("M_STEP_LOCK", "RCoil")])
    nets.append(n)

    # 2. Decodificacion de Modos GEMMA (Interruptor-1 = SEL_M0 %I1.3, Interruptor-2 = SEL_M1 %I1.4)
    n = LadNet("Red 2: Modo F1 (0,0) - Automatico Continuo Temporizado",
               "Interruptor-1 izquierda (0) e Interruptor-2 izquierda (0).")
    n.add_rung([[("SEL_M1", True), ("SEL_M0", True)]], outputs=[("M_MODO_F1", "Coil")])
    nets.append(n)

    n = LadNet("Red 3: Modo A2 (1,0) - Ciclo a Ciclo",
               "Interruptor-1 derecha (1) e Interruptor-2 izquierda (0).")
    n.add_rung([[("SEL_M1", True), ("SEL_M0", False)]], outputs=[("M_MODO_A2", "Coil")])
    nets.append(n)

    n = LadNet("Red 4: Modo F5 (0,1) - Verificacion Etapa a Etapa",
               "Interruptor-1 izquierda (0) e Interruptor-2 derecha (1).")
    n.add_rung([[("SEL_M1", False), ("SEL_M0", True)]], outputs=[("M_MODO_F5", "Coil")])
    nets.append(n)

    n = LadNet("Red 5: Modo F4 (1,1) - Manual Piston V1 sin orden",
               "Interruptor-1 derecha (1) e Interruptor-2 derecha (1).")
    n.add_rung([[("SEL_M1", False), ("SEL_M0", False)]], outputs=[("M_MODO_F4", "Coil")])
    nets.append(n)

    # 3. Flanco positivo de S_MARCHA / Start Diagonal y Permiso de avance
    n = LadNet("Red 6: Detector flanco positivo Boton Start Cuadrado (0.7) o Diagonal (1.1)",
               "Genera pulso M_FP_MARCHA de un solo scan al presionar Negro 1 (0.7) o Negro 2 (1.1).")
    n.add_rung([
        [("S_MARCHA", False), ("M_PREV_MARCHA", True)],
        [("S_EMERG", False), ("M_PREV_MARCHA", True)],
    ], outputs=[("M_FP_MARCHA", "Coil")])
    nets.append(n)

    n = LadNet("Red 7: Memoria estado previo botones Start (0.7 o 1.1)",
               "Actualiza memoria para deteccion de flanco.")
    n.add_rung([
        [("S_MARCHA", False)],
        [("S_EMERG", False)],
    ], outputs=[("M_PREV_MARCHA", "Coil")])
    nets.append(n)

    n = LadNet("Red 8: Permiso de transicion GRAFCET (M_PERM_AVANCE)",
               "Continuo en F1 y A2; requiere pulso de S_MARCHA en modo F5 Etapa-a-Etapa.")
    n.add_rung([
        [("M_MODO_F1", False)],
        [("M_MODO_A2", False)],
        [("M_MODO_F5", False), ("M_FP_MARCHA", False)],
    ], outputs=[("M_PERM_AVANCE", "Coil")])
    nets.append(n)

    # 3B. Seleccion de Receta: Negro 1 (0.7) = Cuadrado, Negro 2 (1.1) = Diagonal 45
    n = LadNet("Red 8B: Seleccionar Receta CUADRADO (Boton Negro Start/stop-1 = 0.7)",
               "Al pulsar Negro 1 en reposo o en F1/A2, fija trayectoria Cuadrado (M_RUTA_DIAG=0).")
    n.add_rung([
        [("E0_REPOSO", False), ("S_MARCHA", False)],
        [("M_MODO_F5", True), ("S_MARCHA", False), ("M_MODO_F4", True)],
    ], outputs=[("M_RUTA_DIAG", "RCoil")])
    nets.append(n)

    n = LadNet("Red 8C: Seleccionar Receta DIAGONAL 45 (Boton Negro Start/stop-2 = 1.1)",
               "Al pulsar Negro 2 (S_EMERG=1 en %I1.1), fija trayectoria Diagonal 45 (M_RUTA_DIAG=1).")
    n.add_rung(
        [[("S_EMERG", False), ("M_ESTADO_D", True), ("M_MODO_F4", True)]],
        outputs=[("M_RUTA_DIAG", "SCoil")]
    )
    nets.append(n)

    # 4. Seguridad GEMMA D1/D2 (Boton Rojo NC Start/stop-2 %I0.6 = 0; SIN Watchdog para no cortar bajada)
    n = LadNet("Red 9: Disparo Estado GEMMA D1/D2 (Boton Rojo Start/stop-2 = 0)",
               "Al pulsar Rojo 2 NC (SEL_DIAGONAL=0), corta motores/piston y resetea etapas.")
    n.add_rung(
        [[("SEL_DIAGONAL", True)]],
        outputs=[("M_ESTADO_D", "SCoil"), ("M_ESTADO_A6", "RCoil"), ("M_PARO_FIN_CICLO", "RCoil")] +
                [(s, "RCoil") for s in ALL_STAGES]
    )
    nets.append(n)

    # 5. Rearme D2 -> A6 (Boton Rojo Start/stop-1 %I1.0 = 0) o Salida de F4 -> A6
    n = LadNet("Red 10: Rearme D2->A6 (Boton Rojo 1) o Salida de F4->A6",
               "Al pulsar Rojo 1 NC (%I1.0=0) con Rojo 2 suelto (%I0.6=1), o al salir de F4, activa estado A6.")
    n.add_rung(
        [
            [("M_ESTADO_D", False), ("SEL_DIAGONAL", False), ("S_PARO_REARME", True)],
            [("M_PREV_F4", False), ("M_MODO_F4", True)],
        ],
        outputs=[("M_ESTADO_D", "RCoil"), ("M_ESTADO_A6", "SCoil"), ("M_PARO_FIN_CICLO", "RCoil")] +
                [(s, "RCoil") for s in ALL_STAGES]
    )
    nets.append(n)

    n = LadNet("Red 11: Memoria estado previo F4 (M_PREV_F4)",
               "Detecta salida desde F4 (1,1) para forzar retorno automatico A6.")
    n.add_rung([[("M_MODO_F4", False)]], outputs=[("M_PREV_F4", "Coil")])
    nets.append(n)

    # 6. Entrar a modo F4 limpia etapas automaticas
    n = LadNet("Red 12: Entrada a Modo Manual F4",
               "En F4 (1,1) desactiva ciclo automatico y permite accionar piston V1 manualmente con Start.")
    n.add_rung(
        [[("M_MODO_F4", False)]],
        outputs=[("M_ESTADO_A6", "RCoil"), ("M_PARO_FIN_CICLO", "RCoil")] + [(s, "RCoil") for s in ALL_STAGES]
    )
    nets.append(n)

    # 7. Fin de A6 -> A1 (E0_REPOSO)
    n = LadNet("Red 13: Fin de Puesta en Origen A6 -> A1 (E0_REPOSO)",
               "Cuando Xmin y Ymin estan activos en A6, pasa automaticamente a estado de reposo A1.")
    n.add_rung(
        [[("M_ESTADO_A6", False), ("FC_X0", False), ("FC_Y0", False), ("M_ESTADO_D", True)]],
        outputs=[("M_ESTADO_A6", "RCoil"), ("E0_REPOSO", "SCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    # 8. Inicializacion en arranque a E0_REPOSO
    n = LadNet("Red 14: Inicializacion automatica en estado A1 (E0_REPOSO)",
               "Si el PLC arranca sin emergencia, A6, F4 ni etapas activas, inicia en E0_REPOSO.")
    n.add_rung(
        [[("M_ESTADO_D", True), ("M_ESTADO_A6", True), ("M_MODO_F4", True)] + [(s, True) for s in ALL_STAGES]],
        outputs=[("E0_REPOSO", "SCoil")]
    )
    nets.append(n)

    # 9. Memoria Paro Fin de Ciclo con Boton Rojo Start/stop-1 (%I1.0=0) y Homing desde reposo
    n = LadNet("Red 15: Memoria Parada Solicitada Fin de Ciclo A2 (Boton Rojo Start/stop-1 = 0)",
               "Si se pulsa Rojo 1 NC (%I1.0=0) durante el ciclo en F1 o A2, concluye la vuelta actual y se detiene en origen.")
    n.add_rung(
        [[("M_MODO_F1", False)], [("M_MODO_A2", False)]],
        post_series=[("E0_REPOSO", True), ("M_ESTADO_A6", True), ("S_PARO_REARME", True), ("SEL_DIAGONAL", False), ("M_ESTADO_D", True)],
        outputs=[("M_PARO_FIN_CICLO", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 16: Retorno manual a origen A6 desde Reposo con Boton Rojo 1 (%I1.0=0)",
               "Si estando en Reposo se pulsa Rojo 1 NC y no esta en (Xmin,Ymin), entra a A6.")
    n.add_rung(
        [[("FC_X0", True)], [("FC_Y0", True)]],
        post_series=[("E0_REPOSO", False), ("S_PARO_REARME", True), ("SEL_DIAGONAL", False), ("M_ESTADO_D", True), ("M_MODO_F4", True), ("M_STEP_LOCK", True)],
        outputs=[("M_ESTADO_A6", "SCoil"), ("E0_REPOSO", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    # 10. Transiciones del GRAFCET de Produccion
    n = LadNet("Red 17: T0 (E0_REPOSO + Flanco Start -> E1_HOMING)",
               "Inicio de ciclo desde A1 con Negro 1 (Cuadrado) o Negro 2 (Diagonal).")
    n.add_rung(
        [[("E0_REPOSO", False), ("M_FP_MARCHA", False), ("M_ESTADO_D", True), ("M_ESTADO_A6", True), ("M_MODO_F4", True), ("M_STEP_LOCK", True)]],
        outputs=[("E1_HOMING", "SCoil"), ("E0_REPOSO", "RCoil"), ("M_PARO_FIN_CICLO", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 18: T1A Divergencia Cuadrado (E1_HOMING + Origen -> E3A_DERECHA)",
               "Al confirmar origen (Xmin, Ymin) con receta Cuadrado (M_RUTA_DIAG=0), avanza hacia Derecha X+.")
    n.add_rung(
        [[("E1_HOMING", False), ("FC_X0", False), ("FC_Y0", False), ("M_RUTA_DIAG", True), ("M_PERM_AVANCE", False), ("M_STEP_LOCK", True)]],
        outputs=[("E3A_DERECHA", "SCoil"), ("E1_HOMING", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 19: T1B Divergencia Diagonal 45 (E1_HOMING + Origen -> E3B_DIAG_IDA)",
               "Al confirmar origen (Xmin, Ymin) con receta Diagonal (M_RUTA_DIAG=1), inicia diagonal simultanea X+ y Y+.")
    n.add_rung(
        [[("E1_HOMING", False), ("FC_X0", False), ("FC_Y0", False), ("M_RUTA_DIAG", False), ("M_PERM_AVANCE", False), ("M_STEP_LOCK", True)]],
        outputs=[("E3B_DIAG_IDA", "SCoil"), ("E1_HOMING", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 21: T3A (E3A_DERECHA + FC_X1 -> E4A_PISTON_ESQ1)",
               "Al llegar a esquina 1 (Xmax, Ymin), saca piston V1 durante 1.0s.")
    n.add_rung(
        [[("E3A_DERECHA", False), ("FC_X1", False), ("M_PERM_AVANCE", False), ("M_STEP_LOCK", True)]],
        outputs=[("E4A_PISTON_ESQ1", "SCoil"), ("E3A_DERECHA", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 22: T4A (E4A_PISTON_ESQ1 + 1.0s -> E4B_METE_ESQ1)",
               "Despues de sacar piston en esquina 1, recoge piston con 0.5 durante 0.8s.")
    n.add_rung(
        [[("E4A_PISTON_ESQ1", False), ("M_T_EST_DN", False), ("M_PERM_AVANCE", False), ("M_STEP_LOCK", True)]],
        outputs=[("E4B_METE_ESQ1", "SCoil"), ("E4A_PISTON_ESQ1", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 22B: T4B (E4B_METE_ESQ1 + 0.8s -> E5A_ARRIBA)",
               "Con el piston recogido en esquina 1, avanza en Y+ hacia arriba.")
    n.add_rung(
        [[("E4B_METE_ESQ1", False), ("M_T_WD_DN", False), ("M_PERM_AVANCE", False), ("M_STEP_LOCK", True)]],
        outputs=[("E5A_ARRIBA", "SCoil"), ("E4B_METE_ESQ1", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 23: T5A (E5A_ARRIBA + FC_Y1 -> E6_PISTON_DEST)",
               "Al llegar a esquina 2 (Xmax, Ymax), saca piston V1 durante 1.0s.")
    n.add_rung(
        [[("E5A_ARRIBA", False), ("FC_Y1", False), ("M_PERM_AVANCE", False), ("M_STEP_LOCK", True)]],
        outputs=[("E6_PISTON_DEST", "SCoil"), ("E5A_ARRIBA", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 24: T3B Convergencia AND Diagonal (E3B_DIAG_IDA + FC_X1 + FC_Y1 -> E6_PISTON_DEST)",
               "Espera ambos sensores Xmax y Ymax y saca piston V1 en esquina destino durante 1.0s.")
    n.add_rung(
        [[("E3B_DIAG_IDA", False), ("FC_X1", False), ("FC_Y1", False), ("M_PERM_AVANCE", False), ("M_STEP_LOCK", True)]],
        outputs=[("E6_PISTON_DEST", "SCoil"), ("E3B_DIAG_IDA", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 24B: T6_EXT (E6_PISTON_DEST + 1.0s -> E6B_METE_DEST)",
               "Despues de sacar piston en esquina 2 (Xmax, Ymax), recoge piston con 0.5 durante 0.8s.")
    n.add_rung(
        [[("E6_PISTON_DEST", False), ("M_T_EST_DN", False), ("M_PERM_AVANCE", False), ("M_STEP_LOCK", True)]],
        outputs=[("E6B_METE_DEST", "SCoil"), ("E6_PISTON_DEST", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 25: T6A Retorno Cuadrado (E6B_METE_DEST + 0.8s -> E7A_IZQUIERDA)",
               "Con receta Cuadrado (M_RUTA_DIAG=0), con el piston ya recogido regresa hacia Izquierda X-.")
    n.add_rung(
        [[("E6B_METE_DEST", False), ("M_T_WD_DN", False), ("M_RUTA_DIAG", True), ("M_PERM_AVANCE", False), ("M_STEP_LOCK", True)]],
        outputs=[("E7A_IZQUIERDA", "SCoil"), ("E6B_METE_DEST", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 26: T6B Retorno Diagonal (E6B_METE_DEST + 0.8s -> E7B_DIAG_VUELTA)",
               "Con receta Diagonal (M_RUTA_DIAG=1), con el piston ya recogido regresa en diagonal hacia origen.")
    n.add_rung(
        [[("E6B_METE_DEST", False), ("M_T_WD_DN", False), ("M_RUTA_DIAG", False), ("M_PERM_AVANCE", False), ("M_STEP_LOCK", True)]],
        outputs=[("E7B_DIAG_VUELTA", "SCoil"), ("E6B_METE_DEST", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 27: T7A (E7A_IZQUIERDA + FC_X0 -> E7C_PISTON_ESQ3)",
               "Al llegar a esquina 3 (Xmin, Ymax), saca piston V1 durante 1.0s.")
    n.add_rung(
        [[("E7A_IZQUIERDA", False), ("FC_X0", False), ("M_PERM_AVANCE", False), ("M_STEP_LOCK", True)]],
        outputs=[("E7C_PISTON_ESQ3", "SCoil"), ("E7A_IZQUIERDA", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 27B: T7C (E7C_PISTON_ESQ3 + 1.0s -> E7D_METE_ESQ3)",
               "Despues de sacar piston en esquina 3, recoge piston con 0.5 durante 0.8s.")
    n.add_rung(
        [[("E7C_PISTON_ESQ3", False), ("M_T_EST_DN", False), ("M_PERM_AVANCE", False), ("M_STEP_LOCK", True)]],
        outputs=[("E7D_METE_ESQ3", "SCoil"), ("E7C_PISTON_ESQ3", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 27C: T7D (E7D_METE_ESQ3 + 0.8s -> E8A_ABAJO)",
               "Con el piston recogido en esquina 3, desciende en Y- hasta Ymin sin Watchdog.")
    n.add_rung(
        [[("E7D_METE_ESQ3", False), ("M_T_WD_DN", False), ("M_PERM_AVANCE", False), ("M_STEP_LOCK", True)]],
        outputs=[("E8A_ABAJO", "SCoil"), ("E7D_METE_ESQ3", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 28: T8A (E8A_ABAJO + FC_Y0 -> E9_EVAL_CICLO)",
               "Al confirmar llegada abajo a esquina inicial (Xmin, Ymin), evalua fin de ciclo sin sacar piston.")
    n.add_rung(
        [[("E8A_ABAJO", False), ("FC_Y0", False), ("M_PERM_AVANCE", False), ("M_STEP_LOCK", True)]],
        outputs=[("E9_EVAL_CICLO", "SCoil"), ("E8A_ABAJO", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 29: T7B Convergencia AND Retorno Diagonal (E7B_DIAG_VUELTA + FC_X0 + FC_Y0 -> E9_EVAL_CICLO)",
               "Espera confirmacion de ambos origenes Xmin y Ymin antes de cerrar ciclo.")
    n.add_rung(
        [[("E7B_DIAG_VUELTA", False), ("FC_X0", False), ("FC_Y0", False), ("M_PERM_AVANCE", False), ("M_STEP_LOCK", True)]],
        outputs=[("E9_EVAL_CICLO", "SCoil"), ("E7B_DIAG_VUELTA", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 30: T9_AUTO Continuar F1 tras pausa 1.5s",
               "Si esta en Automatico Continuo F1 sin paro solicitado, tras 1.5s repite ciclo desde E1_HOMING.")
    n.add_rung(
        [[("E9_EVAL_CICLO", False), ("M_MODO_F1", False), ("M_PARO_FIN_CICLO", True), ("M_T_PAUSA_DN", False), ("M_STEP_LOCK", True)]],
        outputs=[("E1_HOMING", "SCoil"), ("E9_EVAL_CICLO", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    n = LadNet("Red 31: T9_STOP Detencion Fin de Ciclo (A2, F5 o Paro Memorizado)",
               "En Ciclo a Ciclo, Etapa a Etapa o Paro de Fin de Ciclo memorizado, vuelve a reposo E0.")
    n.add_rung(
        [[("M_MODO_A2", False)], [("M_MODO_F5", False)], [("M_PARO_FIN_CICLO", False)]],
        post_series=[("E9_EVAL_CICLO", False), ("M_STEP_LOCK", True)],
        outputs=[("E0_REPOSO", "SCoil"), ("E9_EVAL_CICLO", "RCoil"), ("M_PARO_FIN_CICLO", "RCoil"), ("M_STEP_LOCK", "SCoil")]
    )
    nets.append(n)

    # 11. Habilitacion de temporizadores antes de llamar FC1_Timers_GEMMA
    n = LadNet("Red 32: Habilitacion TON Saca Piston (1.0s)",
               "Activa temporizador de 1.0s mientras saca el piston en las 3 esquinas E4A, E6 y E7C.")
    n.add_rung(
        [[("E4A_PISTON_ESQ1", False)], [("E6_PISTON_DEST", False)], [("E7C_PISTON_ESQ3", False)]],
        outputs=[("M_T_EST_IN", "Coil")]
    )
    nets.append(n)

    n = LadNet("Red 33: Habilitacion TON Pausa entre Ciclos F1 (1.5s)",
               "Activa pausa de 1.5s en la esquina inicial antes de repetir ciclo F1.")
    n.add_rung(
        [[("E9_EVAL_CICLO", False), ("M_MODO_F1", False), ("M_PARO_FIN_CICLO", True)]],
        outputs=[("M_T_PAUSA_IN", "Coil")]
    )
    nets.append(n)

    n = LadNet("Red 34: Habilitacion TON Mete Piston (0.8s)",
               "Activa temporizador de 0.8s mientras recoge el piston en E4B, E6B y E7D (reemplaza corte Watchdog).")
    n.add_rung(
        [
            [("E4B_METE_ESQ1", False)],
            [("E6B_METE_DEST", False)],
            [("E7D_METE_ESQ3", False)],
        ],
        outputs=[("M_T_WD_IN", "Coil")]
    )
    nets.append(n)

    n = LadNet("Red 35: Ejecutar bloque SCL de temporizadores IEC y contador",
               "Invoca FC1_Timers_GEMMA (TON_Estacion, TON_PausaCiclo, TON_Watchdog y MW_CONT_CICLOS).")
    n.add_fc_call("FC1_Timers_GEMMA")
    nets.append(n)

    # 12. Salidas fisicas con interbloqueo y limites hardware
    n = LadNet("Red 36: Salida KM_X_POS (%Q0.0) - Motor X Derecha (K2x)",
               "Activa X+ en E3A o E3B con corte por FC_X1, interbloqueo y proteccion de emergencia.")
    n.add_rung(
        [[("E3A_DERECHA", False)], [("E3B_DIAG_IDA", False)]],
        post_series=[("FC_X1", True), ("KM_X_NEG", True), ("M_ESTADO_D", True)],
        outputs=[("KM_X_POS", "Coil")]
    )
    nets.append(n)

    n = LadNet("Red 37: Salida KM_X_NEG (%Q0.1) - Motor X Izquierda (K1x)",
               "Activa X- en E1, E7A, E7B o retorno A6 con corte por FC_X0 e interbloqueo.")
    n.add_rung(
        [[("E1_HOMING", False)], [("E7A_IZQUIERDA", False)], [("E7B_DIAG_VUELTA", False)], [("M_ESTADO_A6", False)]],
        post_series=[("FC_X0", True), ("KM_X_POS", True), ("M_ESTADO_D", True)],
        outputs=[("KM_X_NEG", "Coil")]
    )
    nets.append(n)

    n = LadNet("Red 38: Salida KM_Y_POS (%Q0.2) - Motor Y Arriba (K2y)",
               "Activa Y+ en E5A o E3B con corte por FC_Y1 e interbloqueo.")
    n.add_rung(
        [[("E5A_ARRIBA", False)], [("E3B_DIAG_IDA", False)]],
        post_series=[("FC_Y1", True), ("KM_Y_NEG", True), ("M_ESTADO_D", True)],
        outputs=[("KM_Y_POS", "Coil")]
    )
    nets.append(n)

    n = LadNet("Red 39: Salida KM_Y_NEG (%Q0.3) - Motor Y Abajo (K1y)",
               "Activa Y- en E1, E8A, E7B o retorno A6 con corte por FC_Y0 e interbloqueo.")
    n.add_rung(
        [[("E1_HOMING", False)], [("E8A_ABAJO", False)], [("E7B_DIAG_VUELTA", False)], [("M_ESTADO_A6", False)]],
        post_series=[("FC_Y0", True), ("KM_Y_POS", True), ("M_ESTADO_D", True)],
        outputs=[("KM_Y_NEG", "Coil")]
    )
    nets.append(n)

    n = LadNet("Red 40: Salida EV_PISTON (%Q0.4) - SACA Piston V1 (Bobina 14)",
               "Saca el piston en las 3 esquinas E4A, E6 y E7C, o con Negro 1 en Modo Manual F4.")
    n.add_rung(
        [
            [("E4A_PISTON_ESQ1", False)],
            [("E6_PISTON_DEST", False)],
            [("E7C_PISTON_ESQ3", False)],
            [("M_MODO_F4", False), ("S_MARCHA", False)],
        ],
        post_series=[("M_ESTADO_D", True)],
        outputs=[("EV_PISTON", "Coil")]
    )
    nets.append(n)

    n = LadNet("Red 40B: Salida EV_PISTON_IN (%Q0.5) - METE Piston V1 (Bobina 12)",
               "Recoge el piston en E4B, E6B, E7D, homing E1, retorno A6 o con Negro 2 en Manual F4.")
    n.add_rung(
        [
            [("E4B_METE_ESQ1", False)],
            [("E6B_METE_DEST", False)],
            [("E7D_METE_ESQ3", False)],
            [("E1_HOMING", False)],
            [("M_ESTADO_A6", False)],
            [("M_MODO_F4", False), ("S_EMERG", False)],
        ],
        post_series=[("EV_PISTON", True), ("M_ESTADO_D", True)],
        outputs=[("EV_PISTON_IN", "Coil")]
    )
    nets.append(n)

    n = LadNet("Red 41: Torreta Verde H_VERDE (%Q0.7) - Listo A1 o Automatico F1",
               "Enciende luz verde en reposo A1 o produccion automatica F1 sin fallas.")
    n.add_rung(
        [[("E0_REPOSO", False)], [("M_MODO_F1", False)]],
        post_series=[("M_ESTADO_D", True)],
        outputs=[("H_VERDE", "Coil")]
    )
    nets.append(n)

    n = LadNet("Red 42: Torreta Roja H_ROJO (%Q1.0) - Emergencia D1/D2",
               "Enciende luz roja fija ante parada de emergencia.")
    n.add_rung(
        [[("M_ESTADO_D", False)]],
        outputs=[("H_ROJO", "Coil")]
    )
    nets.append(n)

    n = LadNet("Red 43: Torreta Amarilla H_AMBAR (%Q1.1) - Pausas / A2 / F5 / F4 / A6",
               "Enciende luz ambar durante retorno A6, modos especiales, paro pendiente o piston activo.")
    n.add_rung(
        [
            [("M_ESTADO_A6", False)],
            [("M_MODO_F5", False)],
            [("M_MODO_F4", False)],
            [("M_PARO_FIN_CICLO", False)],
            [("E4A_PISTON_ESQ1", False)],
            [("E4B_METE_ESQ1", False)],
            [("E6_PISTON_DEST", False)],
            [("E6B_METE_DEST", False)],
            [("E7C_PISTON_ESQ3", False)],
            [("E7D_METE_ESQ3", False)],
        ],
        post_series=[("M_ESTADO_D", True)],
        outputs=[("H_AMBAR", "Coil")]
    )
    nets.append(n)

    # Serializar bloque Main [OB1]
    doc = ET.Element("Document")
    ET.SubElement(doc, "Engineering", {"version": "V21"})
    blk = ET.SubElement(doc, "SW.Blocks.OB", {"ID": "0"})
    al = ET.SubElement(blk, "AttributeList")
    ET.SubElement(al, "AutoNumber").text = "true"
    ET.SubElement(al, "HeaderAuthor").text = "Simon Barrera Ruiz"
    ET.SubElement(al, "HeaderFamily").text = "MesaXY_GEMMA"
    ET.SubElement(al, "HeaderName").text = "Main"
    ET.SubElement(al, "HeaderVersion").text = "2.0"

    iface = ET.SubElement(al, "Interface")
    secs = ET.SubElement(iface, "Sections", {"xmlns": "http://www.siemens.com/automation/Openness/SW/Interface/v5"})
    sec_in = ET.SubElement(secs, "Section", {"Name": "Input"})
    ET.SubElement(sec_in, "Member", {"Name": "Initial_Call", "Datatype": "Bool", "Accessibility": "Public", "Informative": "true"})
    ET.SubElement(sec_in, "Member", {"Name": "Remanence", "Datatype": "Bool", "Accessibility": "Public", "Informative": "true"})
    ET.SubElement(secs, "Section", {"Name": "Temp"})
    ET.SubElement(secs, "Section", {"Name": "Constant"})

    ET.SubElement(al, "IsIECCheckEnabled").text = "false"
    ET.SubElement(al, "MemoryLayout").text = "Optimized"
    ET.SubElement(al, "Name").text = "Main"
    ET.SubElement(al, "Namespace")
    ET.SubElement(al, "Number").text = "1"
    ET.SubElement(al, "ProgrammingLanguage").text = "LAD"
    ET.SubElement(al, "SecondaryType").text = "ProgramCycle"
    ET.SubElement(al, "SetENOAutomatically").text = "false"

    ol = ET.SubElement(blk, "ObjectList")
    mt_t = ET.SubElement(ol, "MultilingualText", {"ID": "1", "CompositionName": "Title"})
    ol_t = ET.SubElement(mt_t, "ObjectList")
    mi_t = ET.SubElement(ol_t, "MultilingualTextItem", {"ID": "2", "CompositionName": "Items"})
    al_t = ET.SubElement(mi_t, "AttributeList")
    ET.SubElement(al_t, "Culture").text = "en-US"
    ET.SubElement(al_t, "Text").text = "OB1 Control GEMMA + GRAFCET Dual + Piston V1 - Mesa XY #3"

    cu_id = 3
    for net in nets:
        ol.append(net.to_compile_unit_xml(cu_id))
        cu_id += 5

    raw = ET.tostring(doc, encoding="utf-8")
    return minidom.parseString(raw).toprettyxml(indent="  ", encoding="utf-8").decode("utf-8")


def main():
    csv_path = os.path.join(OUT_DIR, "PLC_Tags_GEMMA_XY.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Name", "DataType", "LogicalAddress", "Comment"])
        for row in PLC_TAGS_GEMMA_XY:
            w.writerow(row)

    scl_path = os.path.join(OUT_DIR, "FC1_Timers_GEMMA.scl")
    with open(scl_path, "w", encoding="utf-8") as f:
        f.write(build_scl_timers())

    xml_path = os.path.join(OUT_DIR, "Main.xml")
    with open(xml_path, "w", encoding="utf-8") as f:
        f.write(build_ob1_gemma_xy_xml())

    print("Generated:", csv_path)
    print("Generated:", scl_path)
    print("Generated:", xml_path)


if __name__ == "__main__":
    main()
