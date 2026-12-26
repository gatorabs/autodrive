import QtQuick

Column {
    id: root
    property var groups: []
    spacing: 18

    Repeater {
        model: root.groups
        delegate: Column {
            required property var modelData
            width: root.width
            spacing: 10
            Text { text: modelData.title; color: Theme.text; font.pixelSize: 15; font.weight: Font.DemiBold }
            Repeater {
                model: modelData.items
                delegate: AppSlider {
                    required property var modelData
                    width: root.width
                    label: modelData.label
                    hint: modelData.hint
                    minimum: modelData.min
                    maximum: modelData.max
                    step: modelData.step
                    value: modelData.value
                    onMoved: v => backend.setValue(modelData.key, v)
                }
            }
        }
    }
}
