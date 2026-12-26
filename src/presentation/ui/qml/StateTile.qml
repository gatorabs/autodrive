import QtQuick

Rectangle {
    id: root
    property string label
    property string reading
    property color tint: Theme.muted
    property bool active: false
    radius: 14
    color: Theme.raised
    border.width: active ? 2 : 0
    border.color: tint

    Column {
        anchors.centerIn: parent
        spacing: 4
        Rectangle { anchors.horizontalCenter: parent.horizontalCenter; width: 10; height: 10; radius: 5; color: root.tint }
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: root.reading; color: Theme.text; font.pixelSize: 14; font.weight: Font.DemiBold }
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: root.label; color: Theme.muted; font.pixelSize: 11 }
    }
}
