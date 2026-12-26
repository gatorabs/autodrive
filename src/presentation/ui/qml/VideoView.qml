import QtQuick

Card {
    id: root
    property string feed
    property string title
    property real inset: 0
    readonly property rect painted: Qt.rect((width - picture.paintedWidth) / 2, (height - picture.paintedHeight) / 2,
                                            picture.paintedWidth, picture.paintedHeight)
    property bool received: false
    signal clicked()
    color: "#050607"
    clip: true

    Image {
        id: picture
        anchors.fill: parent
        anchors.margins: root.inset
        fillMode: Image.PreserveAspectFit
        cache: false
        smooth: true
        visible: root.received
    }
    Item {
        x: root.painted.x
        y: root.painted.y
        width: root.painted.width
        height: root.painted.height
        visible: root.received
        clip: true
        Rectangle {
            anchors.fill: parent
            anchors.margins: -root.radius
            radius: root.radius * 2
            color: "transparent"
            border.width: root.radius
            border.color: Theme.background
        }
    }
    Connections {
        target: backend
        function onFrame(name, number) {
            if (name !== root.feed) return
            picture.source = "image://frames/" + name + "/" + number
            root.received = true
        }
    }
    onFeedChanged: {
        received = false
        picture.source = ""
    }
    Text {
        anchors.centerIn: parent
        visible: !root.received
        text: "Aguardando vídeo"
        color: Theme.muted
        font.pixelSize: 13
    }
    Rectangle {
        x: 10
        y: 10
        width: caption.implicitWidth + 20
        height: 24
        radius: 12
        color: "#b0000000"
        visible: root.title !== ""
        Text { id: caption; anchors.centerIn: parent; text: root.title; color: Theme.text; font.pixelSize: 12 }
    }
    MouseArea {
        anchors.fill: parent
        onClicked: root.clicked()
        cursorShape: Qt.PointingHandCursor
    }
}
