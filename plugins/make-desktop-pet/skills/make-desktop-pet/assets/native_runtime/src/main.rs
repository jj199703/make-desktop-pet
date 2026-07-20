#![windows_subsystem = "windows"]

use std::{
    collections::HashMap,
    env, fs,
    mem::{size_of, zeroed},
    path::PathBuf,
    ptr::copy_nonoverlapping,
    time::{SystemTime, UNIX_EPOCH},
};

use image::{DynamicImage, ImageReader, RgbaImage};
use rust_embed::RustEmbed;
use serde::Deserialize;
use windows::{
    core::{w, PCWSTR},
    Win32::{
        Foundation::{COLORREF, HINSTANCE, HWND, LPARAM, LRESULT, POINT, RECT, SIZE, WPARAM},
        Graphics::Gdi::{
            CreateCompatibleDC, CreateDIBSection, DeleteDC, DeleteObject, GetMonitorInfoW,
            MonitorFromPoint, SelectObject, AC_SRC_ALPHA, AC_SRC_OVER, BITMAPINFO,
            BITMAPINFOHEADER, BI_RGB, BLENDFUNCTION, DIB_RGB_COLORS, HBITMAP, HGDIOBJ, MONITORINFO,
            MONITOR_DEFAULTTONEAREST,
        },
        System::LibraryLoader::GetModuleHandleW,
        UI::{
            HiDpi::{SetProcessDpiAwarenessContext, DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2},
            Input::KeyboardAndMouse::{ReleaseCapture, SetCapture},
            Shell::{
                Shell_NotifyIconW, NIF_ICON, NIF_MESSAGE, NIF_TIP, NIM_ADD, NIM_DELETE,
                NOTIFYICONDATAW,
            },
            WindowsAndMessaging::{
                AppendMenuW, CreatePopupMenu, CreateWindowExW, DefWindowProcW, DestroyMenu,
                DestroyWindow, DispatchMessageW, GetCursorPos, GetMessageW, GetWindowLongPtrW,
                GetWindowRect, LoadCursorW, LoadIconW, PostQuitMessage, RegisterClassW,
                SetForegroundWindow, SetTimer, SetWindowLongPtrW, SetWindowPos, SetWindowTextW,
                ShowWindow, TrackPopupMenu, TranslateMessage, UpdateLayeredWindow, CREATESTRUCTW,
                CS_HREDRAW, CS_VREDRAW, CW_USEDEFAULT, GWLP_USERDATA, HWND_TOPMOST, IDC_ARROW,
                IDI_APPLICATION, MF_SEPARATOR, MF_STRING, MSG, SWP_NOSIZE, SW_HIDE, SW_SHOW,
                TPM_BOTTOMALIGN, TPM_LEFTALIGN, ULW_ALPHA, WINDOW_EX_STYLE, WM_APP, WM_COMMAND,
                WM_DESTROY, WM_LBUTTONDOWN, WM_LBUTTONUP, WM_MOUSEMOVE, WM_NCCREATE, WM_RBUTTONUP,
                WM_TIMER, WNDCLASSW, WS_EX_LAYERED, WS_EX_TOOLWINDOW, WS_EX_TOPMOST, WS_POPUP,
            },
        },
    },
};

const TIMER_ANIMATION: usize = 1;
const TIMER_AMBIENT: usize = 2;
const TRAY_ID: u32 = 1;
const WM_TRAY: u32 = WM_APP + 1;
const CMD_IDLE: usize = 100;
const CMD_WAVE: usize = 101;
const CMD_JUMP: usize = 102;
const CMD_FAILED: usize = 103;
const CMD_WAITING: usize = 104;
const CMD_RUNNING: usize = 105;
const CMD_REVIEW: usize = 106;
const CMD_PAUSE: usize = 120;
const CMD_REDUCED: usize = 121;
const CMD_HOME: usize = 122;
const CMD_EXIT: usize = 123;

#[derive(RustEmbed)]
#[folder = "pet_bundle/"]
struct PetAssets;

#[derive(Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
struct StateSpec {
    #[serde(default)]
    files: Vec<String>,
    #[serde(default)]
    durations_ms: Vec<u32>,
    #[serde(rename = "loop", default)]
    looped: bool,
    #[serde(default)]
    mirror_of: Option<String>,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct PetConfig {
    id: String,
    display_name: String,
    frame_width: u32,
    frame_height: u32,
    scale: f32,
    #[serde(default = "default_margin")]
    screen_margin: i32,
    #[serde(default = "default_click_threshold")]
    click_threshold: i32,
    #[serde(default = "default_ambient_interval")]
    ambient_interval_ms: u32,
    #[serde(default)]
    click_actions: Vec<String>,
    #[serde(default)]
    ambient_actions: Vec<String>,
    states: HashMap<String, StateSpec>,
}

fn default_margin() -> i32 {
    24
}
fn default_click_threshold() -> i32 {
    7
}
fn default_ambient_interval() -> u32 {
    22_000
}

#[derive(Clone)]
struct Frame {
    width: i32,
    height: i32,
    bgra: Vec<u8>,
}

struct AppState {
    config: PetConfig,
    cache: HashMap<String, Vec<Frame>>,
    current_state: String,
    frame_index: usize,
    paused: bool,
    reduced_motion: bool,
    dragging: bool,
    drag_origin: POINT,
    window_origin: POINT,
    last_drag_x: i32,
    click_index: usize,
    tray: NOTIFYICONDATAW,
}

impl AppState {
    fn load() -> Result<Self, String> {
        let config_bytes = PetAssets::get("desktop_pet.json").ok_or("missing desktop_pet.json")?;
        let config: PetConfig = serde_json::from_slice(config_bytes.data.as_ref())
            .map_err(|error| format!("invalid desktop_pet.json: {error}"))?;
        if !config.states.contains_key("idle") {
            return Err("idle state is required".into());
        }
        Ok(Self {
            config,
            cache: HashMap::new(),
            current_state: "idle".into(),
            frame_index: 0,
            paused: false,
            reduced_motion: false,
            dragging: false,
            drag_origin: POINT::default(),
            window_origin: POINT::default(),
            last_drag_x: 0,
            click_index: 0,
            tray: unsafe { zeroed() },
        })
    }

    fn decode_state(&self, name: &str) -> Result<Vec<Frame>, String> {
        let spec = self
            .config
            .states
            .get(name)
            .ok_or_else(|| format!("unknown state: {name}"))?;
        let (files, mirror) = if let Some(source) = &spec.mirror_of {
            let source_spec = self
                .config
                .states
                .get(source)
                .ok_or("invalid mirrorOf state")?;
            (&source_spec.files, true)
        } else {
            (&spec.files, false)
        };
        if files.is_empty() {
            return Err(format!("state has no frames: {name}"));
        }
        files
            .iter()
            .map(|path| {
                let asset = PetAssets::get(path).ok_or_else(|| format!("missing frame: {path}"))?;
                let image = ImageReader::new(std::io::Cursor::new(asset.data.as_ref()))
                    .with_guessed_format()
                    .map_err(|error| error.to_string())?
                    .decode()
                    .map_err(|error| format!("cannot decode {path}: {error}"))?;
                frame_from_image(image, mirror, self.config.scale)
            })
            .collect()
    }

    fn ensure_state(&mut self, name: &str) -> Result<(), String> {
        if !self.cache.contains_key(name) {
            let frames = self.decode_state(name)?;
            self.cache.insert(name.to_string(), frames);
        }
        Ok(())
    }

    fn set_state(&mut self, hwnd: HWND, name: &str, restart: bool) {
        let target = if self.config.states.contains_key(name) {
            name
        } else {
            "idle"
        };
        if target == self.current_state && !restart {
            return;
        }
        if self.ensure_state(target).is_err() {
            return;
        }
        self.current_state = target.to_string();
        self.frame_index = 0;
        self.render(hwnd);
        self.schedule(hwnd);
    }

    fn spec(&self) -> &StateSpec {
        &self.config.states[&self.current_state]
    }

    fn duration(&self) -> u32 {
        if self.reduced_motion {
            return 1000;
        }
        let durations = &self.spec().durations_ms;
        durations
            .get(self.frame_index % durations.len().max(1))
            .copied()
            .unwrap_or(100)
            .max(30)
    }

    fn schedule(&self, hwnd: HWND) {
        unsafe {
            SetTimer(Some(hwnd), TIMER_ANIMATION, self.duration(), None);
        }
    }

    fn advance(&mut self, hwnd: HWND) {
        if self.paused {
            return;
        }
        let count = self
            .cache
            .get(&self.current_state)
            .map(Vec::len)
            .unwrap_or(0);
        if count == 0 {
            return;
        }
        let next = self.frame_index + 1;
        if next >= count {
            if self.spec().looped || self.dragging {
                self.frame_index = 0;
            } else {
                self.set_state(hwnd, "idle", true);
                return;
            }
        } else {
            self.frame_index = next;
        }
        self.render(hwnd);
        self.schedule(hwnd);
    }

    fn render(&self, hwnd: HWND) {
        let Some(frame) = self
            .cache
            .get(&self.current_state)
            .and_then(|frames| frames.get(self.frame_index))
        else {
            return;
        };
        unsafe {
            draw_layered(hwnd, frame);
        }
    }

    fn play_ambient(&mut self, hwnd: HWND) {
        if self.reduced_motion
            || self.dragging
            || self.paused
            || self.current_state != "idle"
            || self.config.ambient_actions.is_empty()
        {
            return;
        }
        let tick = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap_or_default()
            .as_millis() as usize;
        let action = self.config.ambient_actions[tick % self.config.ambient_actions.len()].clone();
        self.set_state(hwnd, &action, true);
    }

    fn click_action(&mut self, hwnd: HWND) {
        if self.config.click_actions.is_empty() {
            return;
        }
        let action =
            self.config.click_actions[self.click_index % self.config.click_actions.len()].clone();
        self.click_index += 1;
        self.set_state(hwnd, &action, true);
    }
}

fn frame_from_image(image: DynamicImage, mirror: bool, scale: f32) -> Result<Frame, String> {
    let mut rgba: RgbaImage = image.into_rgba8();
    if (scale - 1.0).abs() > f32::EPSILON {
        let width = ((rgba.width() as f32 * scale).round() as u32).max(1);
        let height = ((rgba.height() as f32 * scale).round() as u32).max(1);
        rgba = image::imageops::resize(&rgba, width, height, image::imageops::FilterType::Lanczos3);
    }
    if mirror {
        rgba = image::imageops::flip_horizontal(&rgba);
    }
    let (width, height) = rgba.dimensions();
    let mut bgra = Vec::with_capacity((width * height * 4) as usize);
    for pixel in rgba.pixels() {
        let [r, g, b, a] = pixel.0;
        let alpha = a as u16;
        bgra.push(((b as u16 * alpha + 127) / 255) as u8);
        bgra.push(((g as u16 * alpha + 127) / 255) as u8);
        bgra.push(((r as u16 * alpha + 127) / 255) as u8);
        bgra.push(a);
    }
    Ok(Frame {
        width: width as i32,
        height: height as i32,
        bgra,
    })
}

unsafe fn draw_layered(hwnd: HWND, frame: &Frame) {
    let screen_dc = windows::Win32::Graphics::Gdi::GetDC(None);
    let memory_dc = CreateCompatibleDC(Some(screen_dc));
    let info = BITMAPINFO {
        bmiHeader: BITMAPINFOHEADER {
            biSize: size_of::<BITMAPINFOHEADER>() as u32,
            biWidth: frame.width,
            biHeight: -frame.height,
            biPlanes: 1,
            biBitCount: 32,
            biCompression: BI_RGB.0,
            ..Default::default()
        },
        ..Default::default()
    };
    let mut bits = std::ptr::null_mut();
    let bitmap: HBITMAP =
        CreateDIBSection(Some(screen_dc), &info, DIB_RGB_COLORS, &mut bits, None, 0)
            .unwrap_or_default();
    if bitmap.is_invalid() || bits.is_null() {
        let _ = DeleteDC(memory_dc);
        windows::Win32::Graphics::Gdi::ReleaseDC(None, screen_dc);
        return;
    }
    copy_nonoverlapping(frame.bgra.as_ptr(), bits.cast(), frame.bgra.len());
    let previous = SelectObject(memory_dc, HGDIOBJ(bitmap.0));
    let mut rect = RECT::default();
    let _ = GetWindowRect(hwnd, &mut rect);
    let destination = POINT {
        x: rect.left,
        y: rect.top,
    };
    let source = POINT::default();
    let size = SIZE {
        cx: frame.width,
        cy: frame.height,
    };
    let blend = BLENDFUNCTION {
        BlendOp: AC_SRC_OVER as u8,
        BlendFlags: 0,
        SourceConstantAlpha: 255,
        AlphaFormat: AC_SRC_ALPHA as u8,
    };
    let _ = UpdateLayeredWindow(
        hwnd,
        Some(screen_dc),
        Some(&destination),
        Some(&size),
        Some(memory_dc),
        Some(&source),
        COLORREF(0),
        Some(&blend),
        ULW_ALPHA,
    );
    SelectObject(memory_dc, previous);
    let _ = DeleteObject(HGDIOBJ(bitmap.0));
    let _ = DeleteDC(memory_dc);
    windows::Win32::Graphics::Gdi::ReleaseDC(None, screen_dc);
}

fn state_ptr(hwnd: HWND) -> *mut AppState {
    unsafe { GetWindowLongPtrW(hwnd, GWLP_USERDATA) as *mut AppState }
}

unsafe fn with_state(hwnd: HWND, callback: impl FnOnce(&mut AppState)) {
    let pointer = state_ptr(hwnd);
    if !pointer.is_null() {
        callback(&mut *pointer);
    }
}

unsafe extern "system" fn window_proc(
    hwnd: HWND,
    message: u32,
    wparam: WPARAM,
    lparam: LPARAM,
) -> LRESULT {
    match message {
        WM_NCCREATE => {
            let create = &*(lparam.0 as *const CREATESTRUCTW);
            SetWindowLongPtrW(hwnd, GWLP_USERDATA, create.lpCreateParams as isize);
            LRESULT(1)
        }
        WM_TIMER => {
            with_state(hwnd, |state| {
                if wparam.0 == TIMER_ANIMATION {
                    state.advance(hwnd);
                }
                if wparam.0 == TIMER_AMBIENT {
                    state.play_ambient(hwnd);
                }
            });
            LRESULT(0)
        }
        WM_LBUTTONDOWN => {
            let mut cursor = POINT::default();
            let _ = GetCursorPos(&mut cursor);
            let mut rect = RECT::default();
            let _ = GetWindowRect(hwnd, &mut rect);
            with_state(hwnd, |state| {
                state.dragging = true;
                state.drag_origin = cursor;
                state.window_origin = POINT {
                    x: rect.left,
                    y: rect.top,
                };
                state.last_drag_x = cursor.x;
            });
            SetCapture(hwnd);
            LRESULT(0)
        }
        WM_MOUSEMOVE => {
            with_state(hwnd, |state| {
                if !state.dragging {
                    return;
                }
                let mut cursor = POINT::default();
                let _ = GetCursorPos(&mut cursor);
                let x = state.window_origin.x + cursor.x - state.drag_origin.x;
                let y = state.window_origin.y + cursor.y - state.drag_origin.y;
                let _ = SetWindowPos(hwnd, Some(HWND_TOPMOST), x, y, 0, 0, SWP_NOSIZE);
                let dx = cursor.x - state.last_drag_x;
                if dx.abs() >= 2 {
                    let target = if dx > 0 {
                        "running-right"
                    } else {
                        "running-left"
                    };
                    let restart = state.current_state != target;
                    state.set_state(hwnd, target, restart);
                    state.last_drag_x = cursor.x;
                }
            });
            LRESULT(0)
        }
        WM_LBUTTONUP => {
            let _ = ReleaseCapture();
            let mut cursor = POINT::default();
            let _ = GetCursorPos(&mut cursor);
            let mut rect = RECT::default();
            let _ = GetWindowRect(hwnd, &mut rect);
            with_state(hwnd, |state| {
                let distance =
                    (cursor.x - state.drag_origin.x).abs() + (cursor.y - state.drag_origin.y).abs();
                state.dragging = false;
                save_position(&state.config.id, rect.left, rect.top);
                if distance <= state.config.click_threshold {
                    state.click_action(hwnd);
                } else {
                    state.set_state(hwnd, "idle", true);
                }
            });
            LRESULT(0)
        }
        WM_RBUTTONUP => {
            show_menu(hwnd);
            LRESULT(0)
        }
        WM_COMMAND => {
            let command = wparam.0 & 0xffff;
            with_state(hwnd, |state| match command {
                CMD_IDLE => state.set_state(hwnd, "idle", true),
                CMD_WAVE => state.set_state(hwnd, "waving", true),
                CMD_JUMP => state.set_state(hwnd, "jumping", true),
                CMD_FAILED => state.set_state(hwnd, "failed", true),
                CMD_WAITING => state.set_state(hwnd, "waiting", true),
                CMD_RUNNING => state.set_state(hwnd, "running", true),
                CMD_REVIEW => state.set_state(hwnd, "review", true),
                CMD_PAUSE => {
                    state.paused = !state.paused;
                    if !state.paused {
                        state.schedule(hwnd);
                    }
                }
                CMD_REDUCED => {
                    state.reduced_motion = !state.reduced_motion;
                    state.set_state(hwnd, "idle", true);
                }
                CMD_HOME => place_bottom_right(hwnd, state.config.screen_margin),
                CMD_EXIT => {
                    let _ = DestroyWindow(hwnd);
                }
                _ => {}
            });
            LRESULT(0)
        }
        value if value == WM_TRAY => {
            let event = lparam.0 as u32;
            if event == WM_LBUTTONUP {
                let visible =
                    windows::Win32::UI::WindowsAndMessaging::IsWindowVisible(hwnd).as_bool();
                let _ = ShowWindow(hwnd, if visible { SW_HIDE } else { SW_SHOW });
            } else if event == WM_RBUTTONUP {
                show_menu(hwnd);
            }
            LRESULT(0)
        }
        WM_DESTROY => {
            with_state(hwnd, |state| {
                let _ = Shell_NotifyIconW(NIM_DELETE, &state.tray);
            });
            let pointer = state_ptr(hwnd);
            if !pointer.is_null() {
                drop(Box::from_raw(pointer));
            }
            PostQuitMessage(0);
            LRESULT(0)
        }
        _ => DefWindowProcW(hwnd, message, wparam, lparam),
    }
}

unsafe fn show_menu(hwnd: HWND) {
    let menu = CreatePopupMenu().unwrap_or_default();
    if menu.is_invalid() {
        return;
    }
    let items = [
        (CMD_IDLE, w!("休息")),
        (CMD_WAVE, w!("挥手")),
        (CMD_JUMP, w!("跳跃")),
        (CMD_FAILED, w!("失落")),
        (CMD_WAITING, w!("等待")),
        (CMD_RUNNING, w!("工作")),
        (CMD_REVIEW, w!("思考")),
    ];
    for (id, label) in items {
        let _ = AppendMenuW(menu, MF_STRING, id, label);
    }
    let _ = AppendMenuW(menu, MF_SEPARATOR, 0, PCWSTR::null());
    let _ = AppendMenuW(menu, MF_STRING, CMD_PAUSE, w!("暂停/继续动画"));
    let _ = AppendMenuW(menu, MF_STRING, CMD_REDUCED, w!("切换低动态模式"));
    let _ = AppendMenuW(menu, MF_STRING, CMD_HOME, w!("回到屏幕右下角"));
    let _ = AppendMenuW(menu, MF_SEPARATOR, 0, PCWSTR::null());
    let _ = AppendMenuW(menu, MF_STRING, CMD_EXIT, w!("退出桌宠"));
    let mut cursor = POINT::default();
    let _ = GetCursorPos(&mut cursor);
    let _ = SetForegroundWindow(hwnd);
    let _ = TrackPopupMenu(
        menu,
        TPM_LEFTALIGN | TPM_BOTTOMALIGN,
        cursor.x,
        cursor.y,
        Some(0),
        hwnd,
        None,
    );
    let _ = DestroyMenu(menu);
}

fn state_path(id: &str) -> PathBuf {
    let root = env::var_os("LOCALAPPDATA")
        .map(PathBuf::from)
        .unwrap_or_else(env::temp_dir);
    root.join("MakeDesktopPet")
        .join(id)
        .join("state-native.json")
}

fn save_position(id: &str, x: i32, y: i32) {
    let path = state_path(id);
    if let Some(parent) = path.parent() {
        let _ = fs::create_dir_all(parent);
    }
    let _ = fs::write(path, format!(r#"{{"x":{x},"y":{y}}}"#));
}

fn saved_position(id: &str) -> Option<POINT> {
    #[derive(Deserialize)]
    struct SavedPosition {
        x: i32,
        y: i32,
    }
    let value: SavedPosition = serde_json::from_slice(&fs::read(state_path(id)).ok()?).ok()?;
    Some(POINT {
        x: value.x,
        y: value.y,
    })
}

unsafe fn place_bottom_right(hwnd: HWND, margin: i32) {
    let mut rect = RECT::default();
    let _ = GetWindowRect(hwnd, &mut rect);
    let monitor = MonitorFromPoint(
        POINT {
            x: rect.left,
            y: rect.top,
        },
        MONITOR_DEFAULTTONEAREST,
    );
    let mut info = MONITORINFO {
        cbSize: size_of::<MONITORINFO>() as u32,
        ..Default::default()
    };
    let _ = GetMonitorInfoW(monitor, &mut info);
    let width = rect.right - rect.left;
    let height = rect.bottom - rect.top;
    let x = info.rcWork.right - width - margin;
    let y = info.rcWork.bottom - height - margin;
    let _ = SetWindowPos(hwnd, Some(HWND_TOPMOST), x, y, 0, 0, SWP_NOSIZE);
}

fn self_test() -> Result<(), String> {
    let mut state = AppState::load()?;
    let names: Vec<String> = state.config.states.keys().cloned().collect();
    for name in names {
        state.ensure_state(&name)?;
        let frames = &state.cache[&name];
        if frames.len() < 4 {
            return Err(format!("{name}: fewer than four frames"));
        }
        let expected_width =
            ((state.config.frame_width as f32 * state.config.scale).round() as u32).max(1);
        let expected_height =
            ((state.config.frame_height as f32 * state.config.scale).round() as u32).max(1);
        if frames.iter().any(|frame| {
            frame.width as u32 != expected_width || frame.height as u32 != expected_height
        }) {
            return Err(format!("{name}: mixed dimensions"));
        }
    }
    Ok(())
}

fn main() {
    if env::args().any(|argument| argument == "--self-test") {
        if self_test().is_err() {
            std::process::exit(2);
        }
        return;
    }
    unsafe {
        let _ = SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
        let mut state = match AppState::load() {
            Ok(value) => Box::new(value),
            Err(_) => return,
        };
        if state.ensure_state("idle").is_err() {
            return;
        }
        let instance: HINSTANCE = GetModuleHandleW(None).unwrap_or_default().into();
        let class_name = w!("MakeDesktopPetNativeWindow");
        let class = WNDCLASSW {
            style: CS_HREDRAW | CS_VREDRAW,
            lpfnWndProc: Some(window_proc),
            hInstance: instance,
            hCursor: LoadCursorW(None, IDC_ARROW).unwrap_or_default(),
            lpszClassName: class_name,
            ..Default::default()
        };
        if RegisterClassW(&class) == 0 {
            return;
        }
        let width = (state.config.frame_width as f32 * state.config.scale).round() as i32;
        let height = (state.config.frame_height as f32 * state.config.scale).round() as i32;
        let title: Vec<u16> = state
            .config
            .display_name
            .encode_utf16()
            .chain(Some(0))
            .collect();
        let pointer = Box::into_raw(state);
        let hwnd = CreateWindowExW(
            WINDOW_EX_STYLE(WS_EX_LAYERED.0 | WS_EX_TOPMOST.0 | WS_EX_TOOLWINDOW.0),
            class_name,
            PCWSTR(title.as_ptr()),
            WS_POPUP,
            CW_USEDEFAULT,
            CW_USEDEFAULT,
            width,
            height,
            None,
            None,
            Some(instance),
            Some(pointer.cast()),
        )
        .unwrap_or_default();
        if hwnd.0.is_null() {
            drop(Box::from_raw(pointer));
            return;
        }
        let _ = SetWindowTextW(hwnd, PCWSTR(title.as_ptr()));
        with_state(hwnd, |state| {
            state.render(hwnd);
            state.schedule(hwnd);
            SetTimer(
                Some(hwnd),
                TIMER_AMBIENT,
                state.config.ambient_interval_ms,
                None,
            );
            let icon = LoadIconW(None, IDI_APPLICATION).unwrap_or_default();
            let mut tray: NOTIFYICONDATAW = zeroed();
            tray.cbSize = size_of::<NOTIFYICONDATAW>() as u32;
            tray.hWnd = hwnd;
            tray.uID = TRAY_ID;
            tray.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP;
            tray.uCallbackMessage = WM_TRAY;
            tray.hIcon = icon;
            let tip: Vec<u16> = state
                .config
                .display_name
                .encode_utf16()
                .chain(Some(0))
                .collect();
            for (target, source) in tray.szTip.iter_mut().zip(tip) {
                *target = source;
            }
            let _ = Shell_NotifyIconW(NIM_ADD, &tray);
            state.tray = tray;
        });
        if let Some(position) = saved_position(&(*pointer).config.id) {
            let _ = SetWindowPos(
                hwnd,
                Some(HWND_TOPMOST),
                position.x,
                position.y,
                0,
                0,
                SWP_NOSIZE,
            );
        } else {
            place_bottom_right(hwnd, (*pointer).config.screen_margin);
        }
        let _ = ShowWindow(hwnd, SW_SHOW);
        let mut message = MSG::default();
        while GetMessageW(&mut message, None, 0, 0).as_bool() {
            let _ = TranslateMessage(&message);
            DispatchMessageW(&message);
        }
    }
}
