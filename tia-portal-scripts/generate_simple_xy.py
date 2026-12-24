# -*- coding: utf-8 -*-
"""
generate_simple_xy.py
Genera los fuentes SimaticML V21 (Main [OB1] en Ladder LAD y tabla de tags CSV)
para la prueba simple entre el PLC 9 (CPU 1214C AC/DC/Rly, 172.16.49.189) y la Mesa XY #3.
"""
import os
import csv
import xml.etree.ElementTree as ET
from xml.dom import minidom

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "Sources_Simple_XY")
os.makedirs(OUT_DIR, exist_ok=True)

PLC_TAGS_SIMPLE = [
    ("FC_X0", "Bool", "%I0.0", "Limit Switch Xmin (origen X)"),
    ("FC_X1", "Bool", "%I0.1", "Limit Switch Xmax (fin X)"),
    ("FC_Y0", "Bool", "%I0.2", "Limit Switch Ymin (origen Y)"),
    ("FC_Y1", "Bool", "%I0.3", "Limit Switch Ymax (fin Y)"),
    ("S_MARCHA", "Bool", "%I0.7", "Pulsador Marcha NA"),
    ("S_RESET", "Bool", "%I1.2", "Pulsador Reset/Paro NA (opcional, vuelve a Etapa 0)"),
    ("KM_X_POS", "Bool", "%Q0.0", "Motor X Derecha (K2x)"),
    ("KM_X_NEG", "Bool", "%Q0.1", "Motor X Izquierda (K1x)"),
    ("KM_Y_POS", "Bool", "%Q0.2", "Motor Y Arriba (K2y)"),
    ("KM_Y_NEG", "Bool", "%Q0.3", "Motor Y Abajo (K1y)"),
    ("H_VERDE", "Bool", "%Q0.7", "Piloto Verde (Etapa 0 Listo)"),
    ("H_AMBAR", "Bool", "%Q1.1", "Piloto Ambar (Ciclo en ejecucion)"),
    ("E0_REPOSO", "Bool", "%M0.0", "Etapa 0: Reposo esperando S_MARCHA"),
    ("E1_HOMING", "Bool", "%M0.1", "Etapa 1: Busqueda de origen (Xmin, Ymin)"),
    ("E2_AVANCE_X", "Bool", "%M0.2", "Etapa 2: Avance X+ hasta FC_X1"),
    ("E3_AVANCE_Y", "Bool", "%M0.3", "Etapa 3: Avance Y+ hasta FC_Y1"),
    ("E4_RETORNO_X", "Bool", "%M0.4", "Etapa 4: Retorno X- hasta FC_X0"),
    ("E5_RETORNO_Y", "Bool", "%M0.5", "Etapa 5: Retorno Y- hasta FC_Y0"),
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


def build_ob1_simple_xy_xml() -> str:
    nets = []

    # Network 1: Inicializacion automatica a Etapa 0
    n = LadNet(
        "Red 1: Inicializacion automatica a Etapa 0 (Reposo)",
        "Si ninguna etapa esta activa en el arranque del PLC, activa E0_REPOSO."
    )
    n.add_rung(
        [[
            ("E0_REPOSO", True),
            ("E1_HOMING", True),
            ("E2_AVANCE_X", True),
            ("E3_AVANCE_Y", True),
            ("E4_RETORNO_X", True),
            ("E5_RETORNO_Y", True),
        ]],
        outputs=[("E0_REPOSO", "SCoil")]
    )
    nets.append(n)

    # Network 2: Reset manual con S_RESET (%I1.2)
    n = LadNet(
        "Red 2: Reset manual de secuencia (S_RESET)",
        "Al activar S_RESET (%I1.2), retorna inmediatamente a E0_REPOSO y apaga las etapas E1..E5."
    )
    n.add_rung(
        [[("S_RESET", False)]],
        outputs=[
            ("E0_REPOSO", "SCoil"),
            ("E1_HOMING", "RCoil"),
            ("E2_AVANCE_X", "RCoil"),
            ("E3_AVANCE_Y", "RCoil"),
            ("E4_RETORNO_X", "RCoil"),
            ("E5_RETORNO_Y", "RCoil"),
        ]
    )
    nets.append(n)

    # Network 3: Transicion T0: E0_REPOSO + S_MARCHA -> E1_HOMING
    n = LadNet(
        "Red 3: Transicion T0 (E0_REPOSO + S_MARCHA -> E1_HOMING)",
        "Pulso en S_MARCHA (%I0.7) inicia la busqueda de origen (Xmin, Ymin)."
    )
    n.add_rung(
        [[("E0_REPOSO", False), ("S_MARCHA", False)]],
        outputs=[("E1_HOMING", "SCoil"), ("E0_REPOSO", "RCoil")]
    )
    nets.append(n)

    # Network 4: Transicion T1: E1_HOMING + FC_X0 + FC_Y0 -> E2_AVANCE_X
    n = LadNet(
        "Red 4: Transicion T1 (E1_HOMING + FC_X0 + FC_Y0 -> E2_AVANCE_X)",
        "Cuando ambos ejes alcanzan el origen (FC_X0 y FC_Y0 activos), avanza en X+."
    )
    n.add_rung(
        [[("E1_HOMING", False), ("FC_X0", False), ("FC_Y0", False)]],
        outputs=[("E2_AVANCE_X", "SCoil"), ("E1_HOMING", "RCoil")]
    )
    nets.append(n)

    # Network 5: Transicion T2: E2_AVANCE_X + FC_X1 -> E3_AVANCE_Y
    n = LadNet(
        "Red 5: Transicion T2 (E2_AVANCE_X + FC_X1 -> E3_AVANCE_Y)",
        "Al llegar a FC_X1 (Xmax), detiene X+ e inicia avance Y+."
    )
    n.add_rung(
        [[("E2_AVANCE_X", False), ("FC_X1", False)]],
        outputs=[("E3_AVANCE_Y", "SCoil"), ("E2_AVANCE_X", "RCoil")]
    )
    nets.append(n)

    # Network 6: Transicion T3: E3_AVANCE_Y + FC_Y1 -> E4_RETORNO_X
    n = LadNet(
        "Red 6: Transicion T3 (E3_AVANCE_Y + FC_Y1 -> E4_RETORNO_X)",
        "Al llegar a FC_Y1 (Ymax), detiene Y+ e inicia retorno X-."
    )
    n.add_rung(
        [[("E3_AVANCE_Y", False), ("FC_Y1", False)]],
        outputs=[("E4_RETORNO_X", "SCoil"), ("E3_AVANCE_Y", "RCoil")]
    )
    nets.append(n)

    # Network 7: Transicion T4: E4_RETORNO_X + FC_X0 -> E5_RETORNO_Y
    n = LadNet(
        "Red 7: Transicion T4 (E4_RETORNO_X + FC_X0 -> E5_RETORNO_Y)",
        "Al regresar a FC_X0 (Xmin), detiene X- e inicia retorno Y-."
    )
    n.add_rung(
        [[("E4_RETORNO_X", False), ("FC_X0", False)]],
        outputs=[("E5_RETORNO_Y", "SCoil"), ("E4_RETORNO_X", "RCoil")]
    )
    nets.append(n)

    # Network 8: Transicion T5: E5_RETORNO_Y + FC_Y0 + NOT S_MARCHA -> E0_REPOSO
    n = LadNet(
        "Red 8: Transicion T5 (E5_RETORNO_Y + FC_Y0 + NOT S_MARCHA -> E0_REPOSO)",
        "Al regresar a FC_Y0 (Ymin) con S_MARCHA liberado, vuelve a reposo esperando nuevo ciclo."
    )
    n.add_rung(
        [[("E5_RETORNO_Y", False), ("FC_Y0", False), ("S_MARCHA", True)]],
        outputs=[("E0_REPOSO", "SCoil"), ("E5_RETORNO_Y", "RCoil")]
    )
    nets.append(n)

    # Network 9: Salida KM_X_POS (%Q0.0)
    n = LadNet(
        "Red 9: Salida KM_X_POS (%Q0.0) - Motor X Derecha (K2x)",
        "Activa avance X+ en E2_AVANCE_X con corte por limite FC_X1 e interbloqueo con KM_X_NEG."
    )
    n.add_rung(
        [[("E2_AVANCE_X", False), ("FC_X1", True), ("KM_X_NEG", True)]],
        outputs=[("KM_X_POS", "Coil")]
    )
    nets.append(n)

    # Network 10: Salida KM_X_NEG (%Q0.1)
    n = LadNet(
        "Red 10: Salida KM_X_NEG (%Q0.1) - Motor X Izquierda (K1x)",
        "Activa retorno X- en E1_HOMING o E4_RETORNO_X con corte por limite FC_X0 e interbloqueo con KM_X_POS."
    )
    n.add_rung(
        [[("E1_HOMING", False)], [("E4_RETORNO_X", False)]],
        post_series=[("FC_X0", True), ("KM_X_POS", True)],
        outputs=[("KM_X_NEG", "Coil")]
    )
    nets.append(n)

    # Network 11: Salida KM_Y_POS (%Q0.2)
    n = LadNet(
        "Red 11: Salida KM_Y_POS (%Q0.2) - Motor Y Arriba (K2y)",
        "Activa avance Y+ en E3_AVANCE_Y con corte por limite FC_Y1 e interbloqueo con KM_Y_NEG."
    )
    n.add_rung(
        [[("E3_AVANCE_Y", False), ("FC_Y1", True), ("KM_Y_NEG", True)]],
        outputs=[("KM_Y_POS", "Coil")]
    )
    nets.append(n)

    # Network 12: Salida KM_Y_NEG (%Q0.3)
    n = LadNet(
        "Red 12: Salida KM_Y_NEG (%Q0.3) - Motor Y Abajo (K1y)",
        "Activa retorno Y- en E1_HOMING o E5_RETORNO_Y con corte por limite FC_Y0 e interbloqueo con KM_Y_POS."
    )
    n.add_rung(
        [[("E1_HOMING", False)], [("E5_RETORNO_Y", False)]],
        post_series=[("FC_Y0", True), ("KM_Y_POS", True)],
        outputs=[("KM_Y_NEG", "Coil")]
    )
    nets.append(n)

    # Network 13: Piloto H_VERDE (%Q0.7)
    n = LadNet(
        "Red 13: Salida H_VERDE (%Q0.7) - Piloto Verde Sistema Listo",
        "Enciende piloto verde cuando la mesa esta en E0_REPOSO esperando orden."
    )
    n.add_rung(
        [[("E0_REPOSO", False)]],
        outputs=[("H_VERDE", "Coil")]
    )
    nets.append(n)

    # Network 14: Piloto H_AMBAR (%Q1.1)
    n = LadNet(
        "Red 14: Salida H_AMBAR (%Q1.1) - Piloto Ambar Ciclo en Ejecucion",
        "Enciende piloto ambar mientras se ejecuta el recorrido XY (fuera de E0_REPOSO)."
    )
    n.add_rung(
        [[("E0_REPOSO", True)]],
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
    ET.SubElement(al, "HeaderFamily").text = "MesaXY_Simple"
    ET.SubElement(al, "HeaderName").text = "Main"
    ET.SubElement(al, "HeaderVersion").text = "1.0"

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
    ET.SubElement(al_t, "Text").text = "OB1 Prueba Simple Mesa XY #3 - Homing + Cuadrado Completo"

    cu_id = 3
    for net in nets:
        ol.append(net.to_compile_unit_xml(cu_id))
        cu_id += 5

    raw = ET.tostring(doc, encoding="utf-8")
    return minidom.parseString(raw).toprettyxml(indent="  ", encoding="utf-8").decode("utf-8")


def main():
    xml_path = os.path.join(OUT_DIR, "Main.xml")
    with open(xml_path, "w", encoding="utf-8") as f:
        f.write(build_ob1_simple_xy_xml())

    csv_path = os.path.join(OUT_DIR, "PLC_Tags_Simple_XY.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Name", "DataType", "LogicalAddress", "Comment"])
        for row in PLC_TAGS_SIMPLE:
            w.writerow(row)

    print("Generated:", xml_path)
    print("Generated:", csv_path)


if __name__ == "__main__":
    main()
