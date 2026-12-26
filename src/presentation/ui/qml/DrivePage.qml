import QtQuick
import QtQuick.Layouts

RowLayout {
    id: root
    property var t: backend.telemetry
    property string main: "road"
    property var thumbs: ["objects", "edges"]
    readonly property var names: ({ road: "Pista", objects: "Objetos", edges: "Bordas" })
    spacing: 16
    readonly property real videoWidth: Math.floor(Math.min((height - 5.25) * 32 / 27, width - spacing - 340))

    function promote(index) {
        const next = thumbs.slice()
        const previous = main
        main = next[index]
        next[index] = previous
        thumbs = next
    }

    Card {
        Layout.fillWidth: true
        Layout.fillHeight: true
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 20
            spacing: 4
            RowLayout {
                Layout.fillWidth: true
                Text {
                    text: root.t.status || ""
                    color: root.t.status === "Parado" ? Theme.danger : root.t.status === "Manual" ? Theme.warning : Theme.accent
                    font.pixelSize: 16
                    font.weight: Font.DemiBold
                }
                Item { Layout.fillWidth: true }
                Text { text: root.t.gpu ? "GPU" : "CPU"; color: Theme.muted; font.pixelSize: 12 }
            }
            CarInfo {
                Layout.fillWidth: true
                Layout.fillHeight: true
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                text: root.t.reason || ""
                color: Theme.warning
                font.pixelSize: 15
                Layout.preferredHeight: 22
            }
        }
    }

    ColumnLayout {
        Layout.preferredWidth: root.videoWidth
        Layout.maximumWidth: root.videoWidth
        Layout.alignment: Qt.AlignVCenter
        spacing: 12
        VideoView {
            Layout.preferredWidth: root.videoWidth
            Layout.preferredHeight: root.videoWidth * 9 / 16
            feed: root.main
            title: root.names[root.main]
        }
        RowLayout {
            spacing: 12
            Repeater {
                model: 2
                delegate: VideoView {
                    required property int index
                    Layout.preferredWidth: (root.videoWidth - 12) / 2
                    Layout.preferredHeight: (root.videoWidth - 12) * 9 / 32
                    feed: root.thumbs[index]
                    title: root.names[root.thumbs[index]]
                    onClicked: root.promote(index)
                }
            }
        }
    }
}
