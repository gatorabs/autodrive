import QtQuick
import QtQuick.Controls.Basic

Item {
    id: root
    property int current: 0
    property bool stopped: false
    signal selected(int index)
    signal stopClicked()
    readonly property var items: [["drive", "Dirigir"], ["manual", "Manual"], ["settings", "Ajustes"], ["system", "Sistema"]]
    implicitHeight: 68

    Rectangle {
        id: capsule
        anchors.horizontalCenter: parent.horizontalCenter
        width: 4 * 92 + 12
        height: parent.height
        radius: height / 2
        color: Theme.panel
        border.color: Theme.line

        Rectangle {
            x: 6 + root.current * 92
            y: 6
            width: 92
            height: parent.height - 12
            radius: height / 2
            color: Theme.raised
            Behavior on x { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
        }
        Row {
            x: 6
            height: parent.height
            Repeater {
                model: root.items
                delegate: Item {
                    required property int index
                    required property var modelData
                    width: 92
                    height: parent.height
                    opacity: root.current === index ? 1 : area.containsMouse ? 0.75 : 0.45
                    Behavior on opacity { NumberAnimation { duration: 150 } }
                    Column {
                        anchors.centerIn: parent
                        spacing: 3
                        Image {
                            anchors.horizontalCenter: parent.horizontalCenter
                            source: "icons/" + modelData[0] + ".svg"
                            sourceSize: Qt.size(44, 44)
                            width: 22
                            height: 22
                        }
                        Text { anchors.horizontalCenter: parent.horizontalCenter; text: modelData[1]; color: Theme.text; font.pixelSize: 11 }
                    }
                    MouseArea { id: area; anchors.fill: parent; hoverEnabled: true; onClicked: root.selected(index) }
                }
            }
        }
    }

    Rectangle {
        id: power
        anchors.left: capsule.right
        anchors.leftMargin: 16
        width: parent.height
        height: parent.height
        radius: height / 2
        color: root.stopped ? Theme.panel : Theme.danger
        border.width: 3
        border.color: root.stopped ? Theme.success : "#ff8a8e"
        scale: stopArea.pressed ? 0.93 : 1
        Behavior on scale { NumberAnimation { duration: 90 } }
        Accessible.role: Accessible.Button
        Accessible.name: root.stopped ? "Liberar o carro" : "Parar o carro"

        Image {
            anchors.centerIn: parent
            source: root.stopped ? "icons/power_on.svg" : "icons/power.svg"
            sourceSize: Qt.size(64, 64)
            width: 32
            height: 32
        }
        MouseArea {
            id: stopArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: root.stopClicked()
        }
        ToolTip.visible: stopArea.containsMouse
        ToolTip.delay: 400
        ToolTip.text: Accessible.name
    }
}
