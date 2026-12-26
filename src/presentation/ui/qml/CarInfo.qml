import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: root
    property var info: backend.telemetry
    readonly property bool manual: info.status === "Manual" || backend.manual
    readonly property int turn: info.direction === undefined ? 0 : info.direction - 90
    readonly property real offset: info.offset || 0
    spacing: 10

    component Line: RowLayout {
        property string label
        property string reading
        Layout.fillWidth: true
        Text { text: label; color: Theme.muted; font.pixelSize: 13 }
        Item { Layout.fillWidth: true }
        Text { text: reading; color: Theme.text; font.pixelSize: 13 }
    }

    Gauge {
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.minimumHeight: 156
        Layout.maximumHeight: 300
        value: root.info.speed || 0
        tint: root.info.status === "Parado" ? Theme.danger : Theme.accent
    }
    CenterBar {
        Layout.fillWidth: true
        label: "Direção"
        reading: Math.abs(root.turn) < 3 ? "reto" : Math.abs(root.turn) + "° " + (root.turn < 0 ? "à esquerda" : "à direita")
        position: root.turn / 90
    }
    CenterBar {
        Layout.fillWidth: true
        label: "Posição na faixa"
        reading: root.manual ? "sem leitura" : Math.abs(root.offset) < 0.08 ? "centralizado" : Math.round(Math.abs(root.offset) * 100) + "% " + (root.offset < 0 ? "à esquerda" : "à direita")
        position: root.manual ? 0 : root.offset
    }
    RowLayout {
        Layout.fillWidth: true
        spacing: 8
        StateTile {
            Layout.fillWidth: true
            Layout.preferredWidth: 1
            Layout.preferredHeight: 68
            label: "Pessoa"
            reading: root.manual ? "—" : root.info.person ? "À frente" : "Livre"
            active: root.info.person === true
            tint: root.manual ? Theme.line : root.info.person ? Theme.warning : Theme.success
        }
        StateTile {
            Layout.fillWidth: true
            Layout.preferredWidth: 1
            Layout.preferredHeight: 68
            label: "Semáforo"
            reading: root.info.light === 0 ? "Vermelho" : root.info.light === 1 ? "Amarelo" : "—"
            active: root.info.light === 0 || root.info.light === 1
            tint: root.info.light === 0 ? Theme.danger : root.info.light === 1 ? Theme.warning : Theme.line
        }
        StateTile {
            Layout.fillWidth: true
            Layout.preferredWidth: 1
            Layout.preferredHeight: 68
            label: "Placa"
            reading: (root.info.sign || "—").replace("Placa de p", "P").replace("Placa de d", "D")
            active: !!root.info.sign
            tint: root.info.sign ? Theme.warning : Theme.line
        }
    }
    Item { Layout.fillHeight: true }
    Line { label: "Detecção da faixa"; reading: (root.info.laneMs || 0).toFixed(1) + " ms por quadro" }
    Line { label: "Detecção de objetos"; reading: root.manual ? "desligada" : (root.info.objectFps || 0) + " qps" }
    Line { label: "Envio ao carro"; reading: root.info.port ? root.info.port : "desligado" }
    Line { label: "Distância"; reading: root.info.target === undefined || root.info.target === null ? "—" : root.info.target + " px" }
}
