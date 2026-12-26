import QtQuick
import QtQuick.Layouts

Card {
    id: root
    property var rows: backend.processes
    readonly property real largest: rows.length ? rows[0].memory_mb : 1

    component Cell: Text {
        color: Theme.text
        font.pixelSize: 13
        Layout.preferredWidth: 90
        horizontalAlignment: Text.AlignRight
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 10
        Text {
            text: (backend.telemetry.gpu ? "GPU em uso: " + backend.telemetry.gpu : "Sem GPU, usando a CPU")
                  + " · " + root.rows.length + " processos Python · "
                  + Math.round(root.rows.reduce((sum, p) => sum + p.memory_mb, 0)) + " MB"
            color: Theme.muted
            font.pixelSize: 14
        }
        RowLayout {
            Layout.fillWidth: true
            Cell { text: "PID"; color: Theme.muted; horizontalAlignment: Text.AlignLeft }
            Cell { text: "Prioridade"; color: Theme.muted; horizontalAlignment: Text.AlignLeft; Layout.preferredWidth: 140 }
            Item { Layout.fillWidth: true }
            Cell { text: "Memória"; color: Theme.muted }
            Cell { text: "CPU"; color: Theme.muted }
            Cell { text: "E/S"; color: Theme.muted }
        }
        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 8
            model: root.rows
            delegate: RowLayout {
                required property var modelData
                width: ListView.view.width
                height: 28
                Cell { text: modelData.pid; horizontalAlignment: Text.AlignLeft }
                Cell { text: modelData.priority; horizontalAlignment: Text.AlignLeft; Layout.preferredWidth: 140 }
                Item {
                    Layout.fillWidth: true
                    height: 6
                    Rectangle { anchors.fill: parent; radius: 3; color: Theme.raised }
                    Rectangle { width: parent.width * modelData.memory_mb / root.largest; height: 6; radius: 3; color: Theme.accent }
                }
                Cell { text: Math.round(modelData.memory_mb) + " MB" }
                Cell { text: modelData.cpu_percent.toFixed(1) + "%" }
                Cell { text: Math.round(modelData.io_mb) + " MB" }
            }
        }
    }
}
