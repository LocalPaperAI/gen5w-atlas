# Compositor, widgets, and OSD

**Target:** `CE_E.EUR.S5W_L.001.001.260128`, 1920×720 front display. This page documents the Weston/IVI compositor, ApplicationManager registration, global OSD, Home Screen widgets, and AssistantWindow side pane. Technical statements carry an evidence tag: `[VERIFIED-LIVE-VM]` for runtime/config/QML observations, `[VERIFIED-DISASM]` for binary-derived facts, or `[INFERRED-NEEDS-CAR-TEST]` for behavior not observed in the VM/car.

## Architecture and display stacking

- Weston uses `ivi-shell.so` with `ias-backend.so`, loading `ivi-window-manager.so` and `ivi-controller.so`; the 1920 profile selects HDMI1 at 1920×720. `[VERIFIED-LIVE-VM]`
- The profile assigns base layer 1000, workspace-background layer 2000, workspace layer 3000, and application layer 4000. These are configured role IDs; do not infer every runtime surface's exact z-order from the integer alone. `[VERIFIED-LIVE-VM]`
- `ivi-window-manager.so` owns layer/surface insertion and has distinct status-bar-OSD, notification, volume-OSD, and popup handling paths. `set_popup_surface_layout()` looks up its popup layer using internal layer ID 4; `set_osd_surface_layout()` resolves the layer from the surface/window's layer field. `[VERIFIED-DISASM]`
- The shared `libivi-window-manager-api.so.1` exports surface visibility, layout, alpha, parent/child, full-screen, and within-layer top-order APIs (`iwm_set_surface_visible`, `iwm_set_surface_layout`, `iwm_set_surface_alpha`, `iwm_set_parent_child_surface`, `iwm_set_surface_to_full_screen`, `iwm_set_surface_to_top_order_within_layer`, among others). `[VERIFIED-DISASM]`
- The static IVI surface map identifies NotificationManager surface 1030 and AppProjection surface 2110; AppNavi uses 3000/3001. These are surface IDs, not the Weston layer IDs above. `[VERIFIED-DISASM]`
- The live VM ran Weston, ApplicationManager, AppOSDManager, NotificationManager, AppEURadio, AppProjection, and AppHomeScreen concurrently; the AppHomeScreen and AssistantWindow bus names were owned by the same AppHomeScreen PID. `[VERIFIED-LIVE-VM]`

### Stacking interpretation

The main content application occupies the configured application role, while status-bar/notification/OSD and popup layout are separately handled by the IVI manager. `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` A transient AppOSDManager toast was visibly composited over the Home Screen page in a live 1920×720 capture. `[VERIFIED-LIVE-VM]` The call path is therefore proven to overlay the tested Home Screen; whether every OSD subtype remains visible above an active full-screen CarPlay/AppProjection session was **not** established by that capture. The separate IVI OSD route makes that plausible, but it remains a car/runtime test item. `[INFERRED-NEEDS-CAR-TEST]`

## ApplicationManager and notification surfaces

- The session-bus service is `com.lge.hyundai.avn.appmanager`; its `/Information` object exports `com.lge.avn.appmanager.info` status signals, and `/registration` exports `com.lge.avn.appmanager.registration.registration(i,s,s,s,i) -> i` plus `deregistration(i,s) -> i`. `[VERIFIED-LIVE-VM]`
- The manager's `/transition` object exposes `com.lge.avn.appmanager.screentransition.request` overloads `(i,i,i,i,i)->i` and `(i,i,i,i,i,b)->i`, plus `response(i,i)`. These are app/screen coordination interfaces, not an OSD text API. `[VERIFIED-LIVE-VM]`
- ApplicationManager depends on the IVI-window-manager API and carries the `App::manager` Smack executable label. Its observed strings include `iwm_set_surface_position_with_app_id`, `set_surface_to_full_screen`, `set_surface_to_top_order_within_layer`, and its app registration / surface-ready interfaces. `[VERIFIED-DISASM]`
- NotificationManager is a separate running process with a mapped IVI surface (1030); AppOSDManager is another process and has the explicit OSD request endpoint below. Do not treat NotificationManager's popup/notification surface as a generic custom-widget host. `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]`
- `SystemPopup` is a distinct QML/config tree (`/app/share/SystemPopup/qml_eco3.0/`, `popup/noti_popup.xml`, `PopupGenerator.qml`, `mainNoti.qml`); it is for system dialogs/popups rather than the tested transient top-banner request. `[VERIFIED-LIVE-VM]`
- The Statusbar share tree is `/app/share/Statusbar/qml_eco3.0/`; `libStatusbar.so` exposes `AppStatusbarEngine::request(int,int,int,int,int)` and `askCurrentFrontApp()`. Weston/IVI also has a separately named statusbar-OSD layout route. `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]`

## Global OSD: exact interface and tested toast

The live session-bus name, object, and interface are:

| Field | Verified value |
|---|---|
| Service | `com.lge.hkmc.avn.appfunc.AppOSDManager` `[VERIFIED-LIVE-VM]` |
| Object path | `/com/lge/hkmc/avn/appfunc/AppOSDManager` `[VERIFIED-LIVE-VM]` |
| Interface | `com.lge.hkmc.avn.appfunc.appInterface` `[VERIFIED-LIVE-VM]` |
| System OSD method | `NotifySystemOSDRequest(i appId, i index, i plane, i show)`; overload adds `i priority` `[VERIFIED-LIVE-VM]` |
| Generic app OSD methods | `NotifyOSDRequest(ay)` and `NotifyOSDRequest(ay,i)`; hide is `NotifyOSDRequestHide(ay)` `[VERIFIED-LIVE-VM]` |

`AppOSDManager`'s embedded/runtime introspection confirms the signatures above. The raw generic method is a D-Bus byte array (`ay`), not a string argument; the inspected AppOSDManager string inventory contains no `@OSD:` token. `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` The verified documented system-OSD payload is instead a tuple of integers indexing `/app/share/AppOSDManager/systemOSD/systemOSD.xml`: `NotifySystemOSDRequest(0, 300, 0, 1)` selects key index 300, whose configured text key is `STR_VM_OSD_FEATUREUNAVAILABLE` and timeout is 50. `[VERIFIED-LIVE-VM]` Do not send an invented text or `@OSD:` payload through the generic `ay` API; the semantics/serialization for arbitrary `NotifyOSDRequest(ay)` app payloads remain unresolved here. `[VERIFIED-DISASM]` `[INFERRED-NEEDS-CAR-TEST]`

**Live benign test:** from the AppOSDManager session bus, called `NotifySystemOSDRequest(0,300,0,1)` at the object/interface above. D-Bus returned a method reply; the next live screenshot showed the localized “This feature is not available while recording.” message in a translucent gray full-width top banner on the 1920×720 Home Screen. After a six-second wait, the next screenshot showed the normal Home Screen again. `[VERIFIED-LIVE-VM]`

Reproduction command (run in the guest as the privileged observer, using AppOSDManager's session-bus address):

```sh
A="$(tr '\0' '\n' </proc/6854/environ | sed -n 's/^DBUS_SESSION_BUS_ADDRESS=//p')"
DBUS_SESSION_BUS_ADDRESS="$A" dbus-send --session --print-reply \
  --dest=com.lge.hkmc.avn.appfunc.AppOSDManager \
  /com/lge/hkmc/avn/appfunc/AppOSDManager \
  com.lge.hkmc.avn.appfunc.appInterface.NotifySystemOSDRequest \
  int32:0 int32:300 int32:0 int32:1
```

The observed D-Bus reply was `method return sender=:1.145 ...`; the call is void and the actual visual confirmation was the screenshot, not the reply. `[VERIFIED-LIVE-VM]` The active CarPlay case was not staged or captured, so do not claim the banner was live-tested over an active projection session. `[INFERRED-NEEDS-CAR-TEST]`

## Right-side split pane and widget plumbing

### Geometry

- AssistantWindow's root QML loader is local `x=0`; it is `width=640`, and uses `y=0,height=720` in full mode or `y=90,height=630` in non-full mode. `[VERIFIED-LIVE-VM]`
- In a 1920-wide split layout, that 640-pixel local pane corresponds to the right third (global x 1280–1919); the remaining main content is 1280 pixels wide. This global placement follows the wide-screen 2:1 layout and the surface arrangement, but the live VM capture in this run was Home Screen, not a split-pane session. `[INFERRED-NEEDS-CAR-TEST]`
- Independently, the Home Screen widget QML has a navigation widget at `(x=12,y=102)` sized `618×603`, a first list widget at `(642,102)` sized `627×405`, and a second wide-screen list widget at `x=1281,y=102` (its inherited `QWidgetItem` size is `627×405`). `[VERIFIED-LIVE-VM]` These Home Screen tile coordinates are not the compositor's full AssistantWindow pane bounds. `[VERIFIED-LIVE-VM]`

### Who loads and coordinates the widgets

- `AppHomeScreen`'s `Screen_HomeScreen_Widget.qml` binds its navigation tile to `AppHomeModel.naviWidget[0].sourceInput` and its list tiles to `AppHomeModel.listWidget[0/1].sourceInput`; each is loaded through the shared `QWidgetItem.qml` Loader. `[VERIFIED-LIVE-VM]`
- The side pane is owned by AssistantWindow QML. `main.qml` loads `Screen_AppAW.qml` or `Screen_AppAW4G.qml` according to `AWModel.memCarSize`; `Screen_AppAW.qml` lays out a 640-pixel `QHMI_RingList` and routes interaction through `AWQML_Controller`. `[VERIFIED-LIVE-VM]`
- Relevant AssistantWindow context/singletons include `AWModel`, `AWDefinesModel`, `CARD_HMIEVENTS_AW`, `CARD_ENUMS_AW`, and `AWQML_Controller`; the Home Screen branch uses `AppHomeModel`, `ConstantModel`, `defineModel`, `HMIEVENTS`, `AppHome_Enum`, and `QML_Handler`. `[VERIFIED-LIVE-VM]`
- AssistantWindow's `AWModel.isSSShow`, `fullMode`, `showOSD`, and transparency state select side-pane visibility/height and OSD presentation. Its QML sends a “showing OSD” event back through `AWQML_Controller`. `[VERIFIED-LIVE-VM]`
- The existing radio widget plugin is under `/app/plugins/RadioWidget`; AppEURadio is a separately running app process. The Home Screen's list widget model recognizes `RadioPlugin` along with media, Bluetooth audio, DMB, and other built-in widget labels. `[VERIFIED-LIVE-VM]` The integration boundary is model-selected plugin/widget content, not a direct AppEURadio-to-compositor overlay. `[VERIFIED-LIVE-VM]`

### Safe QML hook for a custom split-pane view

For an AssistantWindow-side prototype, the concrete QML entry is `/app/share/AssistantWindow/qml/Screen_AppAW.qml` (use `Screen_AppAW4G.qml` only when the existing `AWModel.memCarSize` branch selects it); extend its pane content in the established 640×630/720 coordinate space. `[VERIFIED-LIVE-VM]` A Home Screen widget is a different target: it must flow through `AppHomeModel`'s `naviWidget`/`listWidget` model and `QWidgetItem.qml` Loader, rather than editing AssistantWindow. `[VERIFIED-LIVE-VM]`

Use the repo's safe volatile overlay pattern for development: stage the patched QML under `/tmp/<mod>/`, set the Smack floor label with `/sbin/chsmack -a "_" <staged-file>`, bind-mount it over only the selected existing QML file, and make the bind mount read-only. `[VERIFIED-LIVE-VM]` The rootfs remains stock on reboot; check `/proc/mounts` first, never stack a duplicate mount, and do not restart/reconfigure the VM as part of this documentation recipe. `[VERIFIED-LIVE-VM]` A custom content component should use only existing Qt 5.4-compatible imports and the component's exposed context; do not copy OEM QML/assets into this atlas. `[VERIFIED-LIVE-VM]` A full, live custom widget injection was not exercised; the exact file and loader hook are static-QML verified. `[INFERRED-NEEDS-CAR-TEST]`

## Catalog Extract

### D-Bus methods

| Bus name / object | Interface / member | Signature or role | Evidence |
|---|---|---|---|
| `com.lge.hyundai.avn.appmanager` `/registration` | `com.lge.avn.appmanager.registration.registration` / `deregistration` | `(i,s,s,s,i)->i` / `(i,s)->i` | `[VERIFIED-LIVE-VM]` |
| `com.lge.hyundai.avn.appmanager` `/transition` | `com.lge.avn.appmanager.screentransition.request` / `response` | `(i,i,i,i,i)->i`, `(i,i,i,i,i,b)->i` / `(i,i)` | `[VERIFIED-LIVE-VM]` |
| `com.lge.hkmc.avn.appfunc.AppOSDManager` `/com/lge/hkmc/avn/appfunc/AppOSDManager` | `com.lge.hkmc.avn.appfunc.appInterface.NotifySystemOSDRequest` | `(iiii)` and `(iiiii)`; system XML index/plane/show tuple | `[VERIFIED-LIVE-VM]` |
| same AppOSDManager object | `NotifyOSDRequest`, `NotifyOSDRequestHide` | `(ay)`, `(ayi)`, hide `(ay)`; raw opaque byte payload | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |

### IVI layers and surfaces

| Kind | ID / role | Meaning | Evidence |
|---|---|---|---|
| Weston layer | 1000 | base | `[VERIFIED-LIVE-VM]` |
| Weston layer | 2000 | workspace background | `[VERIFIED-LIVE-VM]` |
| Weston layer | 3000 | workspace | `[VERIFIED-LIVE-VM]` |
| Weston layer | 4000 | application | `[VERIFIED-LIVE-VM]` |
| IVI surface | 1030 | NotificationManager | `[VERIFIED-DISASM]` |
| IVI surface | 2110 | AppProjection | `[VERIFIED-DISASM]` |
| IVI surface | 3000 / 3001 | AppNavi | `[VERIFIED-DISASM]` |
| IVI internal layer | 4 | popup layout lookup in `set_popup_surface_layout()` | `[VERIFIED-DISASM]` |

### QML injection points

| Component | File / hook | Geometry / model | Evidence |
|---|---|---|---|
| AssistantWindow side pane | `/app/share/AssistantWindow/qml/main.qml` → `Screen_AppAW.qml` or `Screen_AppAW4G.qml`; `QHMI_RingList` in selected screen | 640×720 full, otherwise 640×630 at y=90 | `[VERIFIED-LIVE-VM]` |
| Home Screen navigation tile | `/app/share/AppHomeScreen/qml_eco3.0/HomeScreen/Screen_HomeScreen_Widget.qml` → `QWidgetItem.qml` Loader | `AppHomeModel.naviWidget[0].sourceInput` | `[VERIFIED-LIVE-VM]` |
| Home Screen list tiles | same `Screen_HomeScreen_Widget.qml` → `QWidgetItem.qml` Loader | `AppHomeModel.listWidget[0/1].sourceInput`; second tile visible on wide screen | `[VERIFIED-LIVE-VM]` |
| Built-in radio widget | `/app/plugins/RadioWidget`; model label `RadioPlugin` | existing plugin surface/model, AppEURadio is separate process | `[VERIFIED-LIVE-VM]` |
| Global OSD | `/app/share/AppOSDManager/qml_eco3.0/mainOSD.qml`; `systemOSD/systemOSD.xml` | predefined system OSD presentation and key-index definitions | `[VERIFIED-LIVE-VM]` |

### Verified OSD command

| Command payload | Result |
|---|---|
| `NotifySystemOSDRequest(0,300,0,1)` on the AppOSDManager service/object/interface above | Full-width translucent top banner displayed over Home Screen and disappeared after the configured timeout; call/reply and both screenshots were observed live. `[VERIFIED-LIVE-VM]` |
| Same request while AppProjection is actively displaying a CarPlay session | Not run; full-screen projection overlay behavior remains a car/runtime test. `[INFERRED-NEEDS-CAR-TEST]` |
