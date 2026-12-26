import QtQuick
import QtQuick.Controls.Basic

Button {
    id: control
    property bool primary: false
    implicitHeight: 40
    leftPadding: 18
    rightPadding: 18
    font.pixelSize: 14
    contentItem: Text {
        text: control.text
        font: control.font
        color: Theme.text
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
    }
    background: Rectangle {
        radius: height / 2
        color: control.primary ? Theme.accent : Theme.raised
        opacity: control.down ? 0.7 : control.hovered ? 0.85 : 1
        Behavior on opacity { NumberAnimation { duration: 120 } }
    }
}
