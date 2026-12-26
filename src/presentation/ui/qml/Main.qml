import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

ApplicationWindow {
    id: window
    width: 1440
    height: 860
    minimumWidth: 1100
    minimumHeight: 700
    visible: true
    visibility: Window.Maximized
    title: "Autodrive"
    color: Theme.background

    property int page: 0
    property int requested: 0
    property int settingsSection: 0
    readonly property var pages: ["drive", "manual", "settings", "system"]

    function open(index) {
        if (index === page) return
        const toManual = index === 1 && !backend.manual
        const toDrive = index === 0 && backend.manual
        if (toManual || toDrive) {
            requested = index
            confirm.open()
        } else {
            show(index)
        }
    }
    function show(index) {
        page = index
        backend.setPage(pages[index])
    }

    Connections {
        target: backend
        function onBootChanged() {
            if (backend.ready && backend.manual) window.show(1)
        }
        function onToast(message, tone) {
            toast.text = message
            toastTimer.restart()
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 14
        visible: backend.ready
        Loader {
            Layout.fillWidth: true
            Layout.fillHeight: true
            active: backend.ready
            sourceComponent: [drive, manual, settings, system][window.page]
        }
        Dock {
            Layout.fillWidth: true
            current: window.page
            stopped: backend.telemetry.stopped === true
            onSelected: index => window.open(index)
            onStopClicked: backend.setStopped(!stopped)
        }
    }

    Component { id: drive; DrivePage {} }
    Component { id: manual; ManualPage {} }
    Component {
        id: settings
        SettingsPage {
            section: window.settingsSection
            onSectionChanged: window.settingsSection = section
        }
    }
    Component { id: system; SystemPage {} }

    Column {
        anchors.centerIn: parent
        visible: !backend.ready
        spacing: 18
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: "Autodrive"; color: Theme.text; font.pixelSize: 40; font.weight: Font.Light }
        Rectangle {
            width: 320
            height: 4
            radius: 2
            color: Theme.line
            Rectangle {
                width: parent.width * backend.bootProgress / 100
                height: 4
                radius: 2
                color: Theme.accent
                Behavior on width { NumberAnimation { duration: 250 } }
            }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: backend.bootError ? "Falha ao iniciar: " + backend.bootError : "Iniciando câmeras, portas e GPU"
            color: backend.bootError ? Theme.danger : Theme.muted
            font.pixelSize: 13
        }
    }

    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        y: 24
        width: toast.implicitWidth + 36
        height: 38
        radius: 19
        color: Theme.raised
        border.color: Theme.line
        opacity: toastTimer.running ? 1 : 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 180 } }
        Text { id: toast; anchors.centerIn: parent; color: Theme.text; font.pixelSize: 13 }
        Timer { id: toastTimer; interval: 2500 }
    }

    Popup {
        id: confirm
        anchors.centerIn: Overlay.overlay
        modal: true
        padding: 24
        width: 380
        background: Rectangle { radius: 20; color: Theme.panel; border.color: Theme.line }
        contentItem: Column {
            spacing: 14
            Text { text: window.requested === 1 ? "Ativar o modo manual?" : "Voltar ao modo autônomo?"; color: Theme.text; font.pixelSize: 18; font.weight: Font.DemiBold }
            Text {
                width: parent.width
                wrapMode: Text.WordWrap
                text: window.requested === 1 ? "A velocidade começa em zero e você assume a direção." : "O carro volta a seguir a faixa sozinho."
                color: Theme.muted
                font.pixelSize: 13
            }
            Row {
                spacing: 10
                AppButton { text: "Cancelar"; onClicked: confirm.close() }
                AppButton {
                    text: "Confirmar"
                    primary: true
                    onClicked: {
                        confirm.close()
                        backend.setManual(window.requested === 1)
                        window.show(window.requested)
                    }
                }
            }
        }
    }
}
