import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasma5support 2.0 as Plasma5Support
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PlasmaComponents

PlasmoidItem {
    id: root

    property string usageText: "Loading OpenCode Go usage…"
    property string usageDetail: ""
    property string usageError: ""
    readonly property string helperPath: decodeURIComponent(
        Qt.resolvedUrl("../code/usage.py").toString().replace("file://", ""))

    toolTipMainText: "OpenCode Go usage"
    toolTipSubText: usageError.length > 0
        ? usageError
        : (usageDetail.length > 0 ? usageDetail : usageText)

    Plasma5Support.DataSource {
        id: usageSource
        engine: "executable"
        connectedSources: []

        function refreshUsage() {
            connectSource("/usr/bin/python3 " + JSON.stringify(root.helperPath) + " --json")
        }

        onNewData: function(sourceName, data) {
            disconnectSource(sourceName)
            const output = data["stdout"] || ""
            if (!output) {
                root.usageText = "OpenCode Go usage unavailable"
                root.usageDetail = ""
                root.usageError = data["stderr"] || "Usage helper returned no output"
                return
            }
            try {
                const result = JSON.parse(output.trim())
                root.usageText = result.label || "OpenCode Go usage unavailable"
                root.usageDetail = result.tooltip || ""
                root.usageError = result.error || ""
            } catch (error) {
                root.usageText = "OpenCode Go usage unavailable"
                root.usageDetail = ""
                root.usageError = "Could not read usage response"
            }
        }
    }

    Timer {
        interval: 60000
        running: true
        repeat: true
        triggeredOnStart: true
        onTriggered: usageSource.refreshUsage()
    }

    compactRepresentation: Item {
        Layout.minimumWidth: label.implicitWidth + 12
        Layout.minimumHeight: label.implicitHeight
        PlasmaComponents.Label {
            id: label
            anchors.centerIn: parent
            text: root.usageText
            font.family: "monospace"
            font.pixelSize: theme.smallestFont.pixelSize
        }
    }

    fullRepresentation: PlasmaComponents.Label {
        text: root.usageError.length > 0
            ? root.usageError
            : (root.usageDetail.length > 0 ? root.usageDetail : root.usageText)
        font.family: "monospace"
        padding: 12
        wrapMode: Text.Wrap
    }
}
