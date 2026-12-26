import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

RowLayout {
    id: root
    property int section: 0
    readonly property var sections: ["Fontes e portas", "Perspectiva", "Faixa", "Objetos", "Avançado", "Opções"]
    spacing: 16

    Card {
        Layout.preferredWidth: 220
        Layout.fillHeight: true
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 12
            spacing: 4
            Repeater {
                model: root.sections
                delegate: Rectangle {
                    required property int index
                    required property string modelData
                    Layout.fillWidth: true
                    Layout.preferredHeight: 42
                    radius: 12
                    color: root.section === index ? Theme.raised : "transparent"
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        x: 14
                        text: modelData
                        color: root.section === index ? Theme.text : Theme.muted
                        font.pixelSize: 14
                    }
                    MouseArea { anchors.fill: parent; onClicked: root.section = index }
                }
            }
            Item { Layout.fillHeight: true }
            AppButton { Layout.fillWidth: true; text: "Salvar como padrão"; onClicked: backend.saveDefaults() }
            AppButton { Layout.fillWidth: true; text: "Restaurar padrão"; onClicked: backend.restoreDefaults() }
        }
    }

    Loader {
        Layout.fillWidth: true
        Layout.fillHeight: true
        sourceComponent: [devicesPage, perspectivePage, lanePage, objectsPage, advancedPage, optionsPage][root.section]
    }

    component Scroller: Card {
        id: scroller
        default property alias content: holder.data
        Flickable {
            id: flick
            anchors.fill: parent
            anchors.margins: 24
            contentHeight: holder.childrenRect.height
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar {}
            Item {
                id: holder
                width: Math.min(flick.width - 16, 640)
                height: childrenRect.height
            }
        }
    }

    Component {
        id: devicesPage
        Scroller {
            Column {
                width: parent.width
                spacing: 10
                Text { text: "Câmera da pista"; color: Theme.muted; font.pixelSize: 13 }
                AppCombo { id: lane; width: parent.width; model: backend.devices.sources; current: backend.devices.lane || "" }
                Text { text: "Câmera de objetos (pessoas e placas)"; color: Theme.muted; font.pixelSize: 13 }
                AppCombo { id: objects; width: parent.width; model: backend.devices.sources; current: backend.devices.object || "" }
                AppButton { text: "Usar estas fontes"; primary: true; onClicked: backend.applySources(lane.chosen, objects.chosen) }
                Item { width: 1; height: 14 }
                Text { text: "Porta de controle do carro"; color: Theme.muted; font.pixelSize: 13 }
                AppCombo { id: sender; width: parent.width; model: (backend.devices.ports || []).map(p => ({ text: p, value: p })); current: backend.devices.sender || "" }
                Text { text: "Porta da parada de segurança"; color: Theme.muted; font.pixelSize: 13 }
                AppCombo { id: safety; width: parent.width; model: (backend.devices.ports || []).map(p => ({ text: p, value: p })); current: backend.devices.safety || "" }
                Row {
                    spacing: 10
                    AppButton { text: "Conectar"; primary: true; onClicked: backend.applyPorts(safety.chosen, sender.chosen) }
                    AppButton { text: "Procurar dispositivos"; onClicked: backend.refreshDevices() }
                }
            }
        }
    }

    Component {
        id: perspectivePage
        RowLayout {
            spacing: 16
            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 12
                VideoView {
                    id: road
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    feed: "road"
                    inset: 14
                    title: "Arraste os quatro cantos sobre a faixa"
                    Repeater {
                        model: [["tl_x", "tl_y"], ["tr_x", "tr_y"], ["bl_x", "bl_y"], ["br_x", "br_y"]]
                        delegate: Rectangle {
                            id: handle
                            required property var modelData
                            function read(key) {
                                for (const group of backend.settings.perspective || [])
                                    for (const item of group.items)
                                        if (item.key === key) return item.value
                                return 0
                            }
                            property real px: read(modelData[0])
                            property real py: read(modelData[1])
                            visible: road.received
                            width: 22
                            height: 22
                            radius: 11
                            color: Theme.accent
                            border.color: Theme.text
                            border.width: 2
                            x: road.painted.x + px / 480 * road.painted.width - 11
                            y: road.painted.y + py / 270 * road.painted.height - 11
                            MouseArea {
                                anchors.fill: parent
                                anchors.margins: -8
                                cursorShape: Qt.SizeAllCursor
                                preventStealing: true
                                onPositionChanged: mouse => {
                                    const p = mapToItem(road, mouse.x, mouse.y)
                                    handle.px = Math.round(Math.max(0, Math.min(480, (p.x - road.painted.x) / road.painted.width * 480)))
                                    handle.py = Math.round(Math.max(0, Math.min(270, (p.y - road.painted.y) / road.painted.height * 270)))
                                    backend.setValue(handle.modelData[0], handle.px)
                                    backend.setValue(handle.modelData[1], handle.py)
                                }
                                onReleased: {
                                    backend.reloadSettings()
                                    handle.px = Qt.binding(() => handle.read(handle.modelData[0]))
                                    handle.py = Qt.binding(() => handle.read(handle.modelData[1]))
                                }
                            }
                        }
                    }
                }
                VideoView {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 170
                    feed: "top"
                    title: "Vista de cima"
                }
            }
            Scroller {
                Layout.preferredWidth: 340
                Layout.fillHeight: true
                SliderGroups { width: parent.width; groups: backend.settings.perspective || [] }
            }
        }
    }

    Component { id: lanePage; Scroller { SliderGroups { width: parent.width; groups: backend.settings.lane || [] } } }
    Component { id: objectsPage; Scroller { SliderGroups { width: parent.width; groups: backend.settings.objects || [] } } }
    Component { id: advancedPage; Scroller { SliderGroups { width: parent.width; groups: backend.settings.advanced || [] } } }

    Component {
        id: optionsPage
        Scroller {
            Column {
                width: parent.width
                spacing: 6
                Repeater {
                    model: backend.options
                    delegate: Item {
                        required property var modelData
                        width: parent.width
                        height: 48
                        Text { anchors.verticalCenter: parent.verticalCenter; text: modelData.label; color: Theme.text; font.pixelSize: 14 }
                        Rectangle {
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            width: 46
                            height: 26
                            radius: 13
                            color: modelData.value ? Theme.accent : Theme.line
                            Rectangle { x: modelData.value ? 23 : 3; y: 3; width: 20; height: 20; radius: 10; color: Theme.text }
                        }
                        MouseArea { anchors.fill: parent; onClicked: backend.setOption(modelData.key, !modelData.value) }
                    }
                }
            }
        }
    }
}
