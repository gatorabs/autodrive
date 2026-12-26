import QtQuick
import QtQuick.Controls.Basic

Column {
    id: root
    property string label
    property string hint
    property real minimum: 0
    property real maximum: 100
    property real step: 1
    property real value: 0
    signal moved(real value)
    spacing: 2

    Item {
        width: root.width
        height: 20
        Text { text: root.label; color: Theme.muted; font.pixelSize: 13 }
        Text {
            anchors.right: parent.right
            text: root.step < 1 ? slider.value.toFixed(3) : Math.round(slider.value)
            color: Theme.text
            font.pixelSize: 13
            font.weight: Font.DemiBold
        }
    }

    Slider {
        id: slider
        width: root.width
        height: 26
        from: root.minimum
        to: root.maximum
        stepSize: root.step
        value: root.value
        wheelEnabled: false
        onMoved: root.moved(value)
        ToolTip.visible: hovered && root.hint !== ""
        ToolTip.delay: 500
        ToolTip.text: root.hint
        background: Rectangle {
            x: slider.leftPadding
            y: slider.height / 2 - 2
            width: slider.availableWidth
            height: 4
            radius: 2
            color: Theme.line
            Rectangle { width: slider.visualPosition * parent.width; height: 4; radius: 2; color: Theme.accent }
        }
        handle: Rectangle {
            x: slider.leftPadding + slider.visualPosition * (slider.availableWidth - width)
            y: slider.height / 2 - height / 2
            width: 16
            height: 16
            radius: 8
            color: Theme.text
            scale: slider.pressed ? 1.25 : 1
            Behavior on scale { NumberAnimation { duration: 100 } }
        }
    }
}
