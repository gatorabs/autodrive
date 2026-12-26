import QtQuick
import QtQuick.Controls.Basic

ComboBox {
    id: control
    property string current
    readonly property string chosen: {
        for (let i = 0; i < count; i++)
            if (textAt(i) === editText) return valueAt(i)
        return editText
    }
    editable: true
    textRole: "text"
    valueRole: "value"
    implicitHeight: 40
    font.pixelSize: 14
    wheelEnabled: false

    function sync() {
        for (let i = 0; i < count; i++)
            if (valueAt(i) === current) { currentIndex = i; editText = textAt(i); return }
        currentIndex = -1
        editText = current
    }
    onCurrentChanged: sync()
    onModelChanged: Qt.callLater(sync)
    Component.onCompleted: Qt.callLater(sync)

    contentItem: TextField {
        leftPadding: 14
        text: control.editText
        color: Theme.text
        font: control.font
        verticalAlignment: Text.AlignVCenter
        selectByMouse: true
        background: null
    }
    background: Rectangle {
        radius: 12
        color: Theme.raised
        border.color: control.activeFocus ? Theme.accent : Theme.line
    }
    delegate: ItemDelegate {
        required property var modelData
        required property int index
        width: control.width
        highlighted: control.highlightedIndex === index
        contentItem: Text { text: modelData.text; color: Theme.text; font.pixelSize: 14; elide: Text.ElideRight }
        background: Rectangle { color: highlighted ? Theme.line : Theme.raised }
    }
    popup: Popup {
        y: control.height + 4
        width: control.width
        padding: 4
        implicitHeight: Math.min(contentItem.implicitHeight + 8, 260)
        contentItem: ListView {
            clip: true
            implicitHeight: contentHeight
            model: control.delegateModel
            currentIndex: control.highlightedIndex
        }
        background: Rectangle { radius: 12; color: Theme.raised; border.color: Theme.line }
    }
}
