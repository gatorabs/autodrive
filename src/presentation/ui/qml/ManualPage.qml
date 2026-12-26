import QtQuick
import QtQuick.Layouts

RowLayout {
    id: root
    property var t: backend.telemetry
    property real direction: 90
    property real speed: 0
    spacing: 16

    function send(newDirection, newSpeed) {
        direction = newDirection
        speed = newSpeed
        backend.drive(direction, speed)
    }
    Component.onCompleted: {
        if (t.direction !== undefined) direction = t.direction
    }
    Connections {
        target: backend
        function onTelemetryChanged() {
            if (backend.telemetry.halted) root.speed = 0
        }
    }

    VideoView {
        Layout.fillWidth: true
        Layout.fillHeight: true
        feed: "manual"
        title: "Visão do motorista"
    }

    Card {
        Layout.preferredWidth: 380
        Layout.fillHeight: true
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 22
            spacing: 14
            Text {
                Layout.alignment: Qt.AlignHCenter
                text: Math.round(root.speed)
                color: Theme.text
                font.pixelSize: 72
                font.weight: Font.Light
            }
            Item {
                id: wheel
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: 180
                Layout.preferredHeight: 180
                Item {
                    anchors.fill: parent
                    rotation: root.direction - 90
                    Behavior on rotation { NumberAnimation { duration: 80 } }
                    Rectangle { anchors.fill: parent; radius: 90; color: "transparent"; border.color: Theme.text; border.width: 10 }
                    Rectangle { anchors.centerIn: parent; width: 160; height: 10; color: Theme.text }
                    Rectangle { x: 85; y: 90; width: 10; height: 84; color: Theme.text }
                    Rectangle { anchors.centerIn: parent; width: 48; height: 48; radius: 24; color: Theme.raised; border.color: Theme.text; border.width: 3 }
                }
                MouseArea {
                    anchors.fill: parent
                    function turn(mouse) {
                        const angle = Math.atan2(mouse.x - 90, 90 - mouse.y) * 180 / Math.PI
                        root.send(Math.round(Math.max(0, Math.min(180, 90 + angle))), root.speed)
                    }
                    onPressed: mouse => turn(mouse)
                    onPositionChanged: mouse => turn(mouse)
                }
            }
            AppButton {
                Layout.alignment: Qt.AlignHCenter
                text: "Centralizar"
                onClicked: root.send(90, root.speed)
            }
            AppSlider {
                Layout.fillWidth: true
                label: "Direção (90 é reto)"
                maximum: 180
                value: root.direction
                onMoved: v => root.send(v, root.speed)
            }
            AppSlider {
                Layout.fillWidth: true
                label: "Velocidade"
                maximum: 255
                value: root.speed
                enabled: !root.t.halted
                onMoved: v => root.send(root.direction, v)
            }
            Item { Layout.fillHeight: true }
            AppCombo {
                id: source
                Layout.fillWidth: true
                model: backend.devices.sources
                current: backend.devices.manual || ""
            }
            AppButton {
                Layout.fillWidth: true
                text: "Usar esta câmera"
                onClicked: backend.applyManualSource(source.chosen)
            }
        }
    }
}
