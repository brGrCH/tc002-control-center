# User guide

[Back to the overview](../README.md) · [Deutsch](guide.de.md)

## App tiles and rotation

Drag app tiles or use their arrow controls to reorder them. Hiding or reordering takes effect immediately and can be undone for 15 seconds. Find a manually hidden app below the rotation. A scheduled app stays at its position with the reason it is hidden. Use the tile menu to delete a published app, or the trash icon to delete a draft.

Set a duration in seconds for each published layout. A duration of `0` uses the clock's default. **Show** switches to the app and resumes rotation. Pinning pauses rotation until you resume it. The clock supplies the available transitions. **Quick access** (`Ctrl+K`) finds apps, templates and panel pages.

## Layout, layers and rules

Drag an element to move it or drag its edges and corners to resize it. The frontmost layer is at the top of the layer list. Duplicate a selected element with `Ctrl+D`, move it one pixel with the arrow keys or remove it with `Delete`. `Ctrl+Z` and `Ctrl+Y` undo and redo up to 30 edits in the open layout. Save a draft before ending your session. After switching panel pages, a new unsaved layout can be resumed from the overview.

Select a sensor by name or ID. Numeric text supports automatic precision or 0–6 decimal places, the sensor's unit or a custom unit, and an optional space. A gradient interpolates between two or three thresholds. Up to twelve ordered rules can change text, icon, visibility, colour or animation. For each property, the first matching rule wins. App and element backgrounds can blink, change colour or move a gradient.

Charts use Recorder history over 1, 6 or 24 hours. Choose a line to show changes over time or columns to show the highest reading in each interval. Gaps in the history stay visible. The TC002 palette offers backgrounds and accents for low brightness. Use the clock test to judge colours at the brightness you actually use.

## Icons, fonts and templates

Open **Templates** to choose a layout, assign entities and preview each page. Hourly weather needs a weather entity that supports hourly forecasts. Now playing needs a media player, and next waste collection uses a calendar. Add up to eight pages in the editor to keep several readings in the same rotation slot.

Use the offline library, search Iconify or import PNG, JPEG, WebP or GIF files. Place an icon horizontally and vertically within its box. Fixed 6, 8 and 12 px sizes keep the artwork crisp when you resize the box. The icon designer supports a 6, 8, 12 or 16 px grid and animations of up to 16 frames. GIF import uses a still frame when the browser cannot decode the animation.

The preview uses the glyphs of the twelve native AWTRIX panel fonts. The larger Chunky sizes render as pixel graphics at 10, 12, 14 or 16 px. Choose a native font for scrolling text. Import an app or template as JSON, assign its entities and preview it as a draft before publishing. When importing native AWTRIX JSON, the dialog identifies any fields that need manual editing.

## Schedules and the display

Set days and time windows on each app tile. A visibility rule can require all or any of up to six entity conditions. The manual switch and weekly window also apply. Display schedules can run overnight. The selected weekday is the start day. A rule with no end time changes the state once. Manual adjustments last until the next planned or sensor-driven change.

To include an app in the rotation only on the day of an event, open **Rules & schedules** and choose **Show only when…**. Select the entity with the event date and choose **Date is today**. The comparison uses the date or ISO timestamp in Home Assistant’s time zone. If the app is manually hidden, select **Show manually** on its tile to enable it.

Set fixed brightness or map a sensor reading in lux to brightness. Display power can follow a switch or motion with a configurable off delay. A scheduled off period takes precedence over motion. Schedules use Home Assistant's time zone. During the spring clock change, a missing time moves to the first valid minute and a fully skipped window is omitted. In autumn, a repeated start runs at the first occurrence and a repeated end at the second.

## Notifications, sound and indicator lights

Set a trigger, design the notification layout and choose whether it may wake the display. Several active notifications alternate. End a notification when its condition clears, after a duration or by acknowledgement. An acknowledged condition can trigger again the next time it becomes true. The display and sound each have their own weekly schedule. Choose silence, a device tone, a stored melody or speech if supported by the clock's installed voice. [AWTRIX audio API](https://github.com/Blueforcer/awtrix-ng/blob/main/docs/reference/http.md#post-apiv1audioplay)

Each of the three indicator lights can be set manually or controlled by up to six ordered entity rules. The first match supplies the state, colour and steady, blink or breathe effect. Without a match the light switches off. A gradient can map a reading to its colour.

## Buttons, rotary knob and automations

Assign short and long presses and both rotary directions to clock actions, scenes, scripts or lights. A knob profile can control one function or switch between apps, brightness and volume. Gestures are also available as device triggers in the Home Assistant automation editor.

Use `show_app` to show an app temporarily or pin it, `resume_rotation` to release it, `send_message` to send text, `acknowledge_notification` to acknowledge an alert and `set_indicator` for a manually controlled light. These actions belong to `tc002_control_center`.

## Backup and recovery

Choose whether to include device settings in **Backup**. If the clock is offline, you can still export saved layouts, rules, schedules, icons and entity assignments from Home Assistant. A full backup adds supported device settings, rotation and the colours and effects of manually controlled indicators. Firmware, credentials and separately installed clock scripts or media need their own backup.

Reconnect the clock before restoring. Review the file's scope and entity assignments. A configuration-only restore skips native settings and rotation order, then reapplies its schedules and rules. If interrupted, reopen **Backup** to resume or return to the recovery point. Restoring the colour of an unlit indicator can briefly light it. Backups from 0.5.0 are supported.

## Troubleshooting and removal

Open **Device → Diagnostics** to see the Home Assistant broker connection, the clock's MQTT status and the local HTTP API separately. The history records disconnects, rejected commands and automatic recovery. After a reconnect the integration checks published apps, due schedules and notifications. You can also start the check manually.

If setup cannot confirm the clock, compare its configured device prefix with the prefix in the form. The retained message on `<prefix>/state/device` identifies the clock. Check its local HTTP address and HTTP credentials separately. Use **Reconfigure** if its address or login changes.

Before removing the integration, you can select firmware control on the buttons page. Removal releases a button lock recorded as belonging to the integration. For an older lock or if the clock was offline, switch off **Block buttons** in the clock's web interface under **Display → App rotation**. [AWTRIX button controls](https://blueforcer.github.io/awtrix-ng/tc002/guides/pushed-apps/#lock-the-buttons)
