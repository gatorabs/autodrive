import QtQuick
import QtQuick.Shapes

Item {
    id: root
    property real value: 0
    property real maximum: 255
    property color tint: Theme.accent
    readonly property real size: Math.min(width, height)

    component Arc: ShapePath {
        property real sweep
        fillColor: "transparent"
        strokeWidth: 10
        capStyle: ShapePath.RoundCap
        PathAngleArc {
            centerX: root.width / 2
            centerY: root.height / 2
            radiusX: root.size / 2 - 8
            radiusY: radiusX
            startAngle: 135
            sweepAngle: sweep
        }
    }

    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        Arc { strokeColor: Theme.line; sweep: 270 }
        Arc {
            strokeColor: root.value > 0 ? root.tint : "transparent"
            sweep: 270 * Math.max(0, Math.min(1, root.value / root.maximum))
        }
    }
    Column {
        anchors.centerIn: parent
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: Math.round(root.value)
            color: Theme.text
            font.pixelSize: root.size * 0.36
            font.weight: Font.Light
        }
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: "rpm"; color: Theme.muted; font.pixelSize: 12 }
    }
}
