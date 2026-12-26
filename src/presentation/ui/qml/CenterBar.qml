import QtQuick

Column {
    id: root
    property string label
    property string reading
    property real position: 0
    spacing: 8

    Item {
        width: root.width
        height: 18
        Text { text: root.label; color: Theme.muted; font.pixelSize: 13 }
        Text { anchors.right: parent.right; text: root.reading; color: Theme.text; font.pixelSize: 13; font.weight: Font.DemiBold }
    }
    Item {
        width: root.width
        height: 14
        readonly property real marker: width / 2 + Math.max(-1, Math.min(1, root.position)) * (width / 2 - 7)
        Rectangle { y: 4; width: parent.width; height: 6; radius: 3; color: Theme.raised }
        Rectangle { y: 4; x: Math.min(parent.width / 2, parent.marker); width: Math.abs(parent.marker - parent.width / 2); height: 6; color: Theme.accent }
        Rectangle { x: parent.width / 2 - 1; width: 2; height: 14; color: Theme.muted }
        Rectangle { x: parent.marker - 7; width: 14; height: 14; radius: 7; color: Theme.text }
    }
}
