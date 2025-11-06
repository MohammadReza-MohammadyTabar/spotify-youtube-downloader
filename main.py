import os
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
import yt_dlp
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import json
from mutagen.mp3 import MP3
from mutagen.id3 import ID3, TIT2, TPE1, TALB, TDRC, TRCK, APIC
import requests
from io import BytesIO
import re
import subprocess
from pathlib import Path

class FFmpegManager:
    @staticmethod
    def setup_ffmpeg():
        """تنظیمات FFmpeg"""
        # اول بررسی کن که آیا FFmpeg در PATH هست
        try:
            result = subprocess.run(["ffmpeg", "-version"], 
                                  capture_output=True, text=True, check=True)
            print("✅ FFmpeg در PATH پیدا شد")
            return True
        except:
            print("⚠️ FFmpeg در PATH پیدا نشد")
            
            # مسیرهای ممکن را بررسی کن
            possible_paths = [
                "C:\\ffmpeg\\bin",
                "C:\\Program Files\\ffmpeg\\bin", 
                "C:\\Program Files (x86)\\ffmpeg\\bin",
                str(Path(__file__).parent / "ffmpeg" / "bin"),
            ]
            
            for path in possible_paths:
                ffmpeg_exe = Path(path) / "ffmpeg.exe"
                if ffmpeg_exe.exists():
                    os.environ["PATH"] = path + os.pathsep + os.environ["PATH"]
                    print(f"✅ FFmpeg در {path} پیدا شد")
                    return True
            
            return False
    
    @staticmethod
    def show_ffmpeg_instructions():
        """نمایش راهنمای نصب FFmpeg"""
        instructions = """
        🔧 برای اجرای برنامه، نیاز به نصب FFmpeg دارید:
        
        روش ۱: دانلود دستی
        ۱. از این لینک دانلود کنید: https://github.com/BtbN/FFmpeg-Builds/releases
        ۲. فایل ffmpeg-master-latest-win64-gpl.zip را Extract کنید
        ۳. پوشه 'bin' را به مسیر سیستم اضافه کنید
        
        روش ۲: استفاده از Chocolatey (در PowerShell با دسترسی Admin):
        choco install ffmpeg -y
        
        روش ۳: دانلود خودکار (تجربی)
        برنامه می‌تواند FFmpeg را به صورت خودکار دانلود کند.
        """
        return instructions

class AdvancedMusicDownloader:
    def __init__(self):
        # تنظیمات پیشفرض
        self.download_path = "downloads"
        self.quality = "192"
        self.metadata_enabled = True
        os.makedirs(self.download_path, exist_ok=True)
        
        # بررسی FFmpeg
        self.check_dependencies()
        
        # تنظیمات اسپاتیفای
        self.setup_spotify()
    
    def check_dependencies(self):
        """بررسی وابستگی‌ها"""
        # بررسی FFmpeg
        if not FFmpegManager.setup_ffmpeg():
            response = messagebox.askyesno(
                "FFmpeg پیدا نشد",
                FFmpegManager.show_ffmpeg_instructions() + "\n\nآیا می‌خواهید ادامه دهید؟"
            )
            if not response:
                exit()
    
    def setup_spotify(self):
        """تنظیمات اسپاتیفای API"""
        try:
            # برای تست می‌تونی از این مقادیر استفاده کنی
            self.sp = spotipy.Spotify(auth_manager=SpotifyClientCredentials(
                client_id='your_client_id_here',
                client_secret='your_client_secret_here'
            ))
        except:
            self.sp = None
            print("⚠️ Spotify API تنظیم نشده - از جستجوی یوتیوب استفاده می‌شود")

    def get_ydl_opts(self):
        """تنظیمات yt-dlp با پشتیبانی از FFmpeg"""
        return {
            'format': 'bestaudio/best',
            'outtmpl': f'{self.download_path}/%(title)s.%(ext)s',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': self.quality,
            }],
            'ffmpeg_location': self.find_ffmpeg_path(),
            'quiet': False,
            'no_warnings': False,
        }
    
    def find_ffmpeg_path(self):
        """پیدا کردن مسیر FFmpeg"""
        try:
            # بررسی مسیرهای مختلف
            paths_to_check = [
                "C:\\ffmpeg\\bin\\ffmpeg.exe",
                "C:\\Program Files\\ffmpeg\\bin\\ffmpeg.exe",
                "C:\\Program Files (x86)\\ffmpeg\\bin\\ffmpeg.exe",
                str(Path(__file__).parent / "ffmpeg" / "bin" / "ffmpeg.exe"),
            ]
            
            for path in paths_to_check:
                if Path(path).exists():
                    return path
            
            # اگر پیدا نشد، از PATH استفاده کن
            return None
        except:
            return None

    # بقیه متدها مانند قبل...
    def extract_album_id(self, url):
        """استخراج آیدی آلبوم از لینک اسپاتیفای"""
        try:
            patterns = [
                r'spotify.com/album/([a-zA-Z0-9]+)',
                r'open.spotify.com/album/([a-zA-Z0-9]+)'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, url)
                if match:
                    return match.group(1)
            return None
        except Exception as e:
            print(f"خطا در استخراج آیدی: {e}")
            return None

    def get_album_info(self, album_url):
        """دریافت اطلاعات آلبوم از اسپاتیفای"""
        try:
            album_id = self.extract_album_id(album_url)
            if not album_id:
                return None, "لینک معتبر نیست"
            
            # اگر Spotify API تنظیم نشده، از روش جایگزین استفاده کن
            if not self.sp:
                return self.get_album_info_fallback(album_url)
            
            album = self.sp.album(album_id)
            tracks = self.sp.album_tracks(album_id)
            
            album_info = {
                'name': album['name'],
                'artist': album['artists'][0]['name'],
                'release_date': album['release_date'],
                'total_tracks': album['total_tracks'],
                'cover_url': album['images'][0]['url'] if album['images'] else None,
                'tracks': []
            }
            
            for track in tracks['items']:
                track_info = {
                    'name': track['name'],
                    'artist': track['artists'][0]['name'],
                    'track_number': track['track_number'],
                    'duration_ms': track['duration_ms'],
                    'search_query': f"{track['name']} {track['artists'][0]['name']} official audio"
                }
                album_info['tracks'].append(track_info)
            
            return album_info, None
            
        except Exception as e:
            return None, f"خطا در دریافت اطلاعات آلبوم: {str(e)}"

    def get_album_info_fallback(self, album_url):
        """روش جایگزین برای دریافت اطلاعات آلبوم"""
        # اینجا می‌تونی از web scraping استفاده کنی
        # یا اطلاعات ثابت برای تست برگردونی
        try:
            # یک نمونه اطلاعات برای تست
            sample_album = {
                'name': 'Sample Album',
                'artist': 'Sample Artist', 
                'release_date': '2023',
                'total_tracks': 3,
                'cover_url': None,
                'tracks': [
                    {
                        'name': 'Track 1',
                        'artist': 'Sample Artist',
                        'track_number': 1,
                        'duration_ms': 180000,
                        'search_query': 'Sample Artist Track 1 official audio'
                    },
                    {
                        'name': 'Track 2', 
                        'artist': 'Sample Artist',
                        'track_number': 2,
                        'duration_ms': 200000,
                        'search_query': 'Sample Artist Track 2 official audio'
                    },
                    {
                        'name': 'Track 3',
                        'artist': 'Sample Artist', 
                        'track_number': 3,
                        'duration_ms': 220000,
                        'search_query': 'Sample Artist Track 3 official audio'
                    }
                ]
            }
            return sample_album, None
        except Exception as e:
            return None, f"خطا در دریافت اطلاعات: {str(e)}"

    def __init__(self):
        # تنظیمات پیشفرض
        self.download_path = "downloads"
        self.quality = "192"
        self.metadata_enabled = True
        os.makedirs(self.download_path, exist_ok=True)
        
        # تنظیمات اسپاتیفای 
        self.setup_spotify()
    
    def setup_spotify(self):
        """تنظیمات اسپاتیفای API"""
        try:
            # می‌تونی از API keys رایگان استفاده کنی
            self.sp = spotipy.Spotify(auth_manager=SpotifyClientCredentials(
                client_id='dc887cff435a4bb8afebb2ce83771543',  # جایگزین کن
                client_secret='d97804c17689402193272047dfdd86d9'  # جایگزین کن
            ))
        except:
            self.sp = None
            print("⚠️ Spotify API تنظیم نشده - از جستجوی یوتیوب استفاده می‌شود")

    def extract_album_id(self, url):
        """استخراج آیدی آلبوم از لینک اسپاتیفای"""
        try:
            # الگوهای مختلف لینک اسپاتیفای
            patterns = [
                r'spotify.com/album/([a-zA-Z0-9]+)',
                r'open.spotify.com/album/([a-zA-Z0-9]+)'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, url)
                if match:
                    return match.group(1)
            return None
        except Exception as e:
            print(f"خطا در استخراج آیدی: {e}")
            return None

    def get_album_info(self, album_url):
        """دریافت اطلاعات آلبوم از اسپاتیفای"""
        try:
            album_id = self.extract_album_id(album_url)
            if not album_id:
                return None, "لینک معتبر نیست"
            
            album = self.sp.album(album_id)
            tracks = self.sp.album_tracks(album_id)
            
            album_info = {
                'name': album['name'],
                'artist': album['artists'][0]['name'],
                'release_date': album['release_date'],
                'total_tracks': album['total_tracks'],
                'cover_url': album['images'][0]['url'] if album['images'] else None,
                'tracks': []
            }
            
            for track in tracks['items']:
                track_info = {
                    'name': track['name'],
                    'artist': track['artists'][0]['name'],
                    'track_number': track['track_number'],
                    'duration_ms': track['duration_ms'],
                    'search_query': f"{track['name']} {track['artists'][0]['name']} official audio"
                }
                album_info['tracks'].append(track_info)
            
            return album_info, None
            
        except Exception as e:
            return None, f"خطا در دریافت اطلاعات آلبوم: {str(e)}"

    def download_cover_image(self, url):
        """دانلود کاور آلبوم"""
        try:
            response = requests.get(url)
            return BytesIO(response.content)
        except:
            return None

    def add_metadata(self, file_path, track_info, album_info, cover_image=None):
        """اضافه کردن متادیتا به فایل MP3"""
        try:
            audio = MP3(file_path, ID3=ID3)
            
            # اضافه کردن تگ‌های ID3 اگر وجود ندارند
            try:
                audio.add_tags()
            except:
                pass
            
            # اضافه کردن متادیتا
            audio.tags.add(TIT2(encoding=3, text=track_info['name']))
            audio.tags.add(TPE1(encoding=3, text=track_info['artist']))
            audio.tags.add(TALB(encoding=3, text=album_info['name']))
            audio.tags.add(TDRC(encoding=3, text=album_info['release_date']))
            audio.tags.add(TRCK(encoding=3, text=str(track_info['track_number'])))
            
            # اضافه کردن کاور
            if cover_image and self.metadata_enabled:
                audio.tags.add(APIC(
                    encoding=3,
                    mime='image/jpeg',
                    type=3,
                    desc='Cover',
                    data=cover_image.getvalue()
                ))
            
            audio.save()
            return True
        except Exception as e:
            print(f"خطا در اضافه کردن متادیتا: {e}")
            return False

    def download_track(self, track_info, album_info, progress_callback=None, error_callback=None):
        """دانلود یک آهنگ"""
        try:
            # تنظیمات yt-dlp با کیفیت انتخابی
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': f'{self.download_path}/%(title)s.%(ext)s',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': self.quality,
                }],
                'quiet': True,
                'no_warnings': True,
            }
            
            # اضافه کردن callback برای پیشرفت
            if progress_callback:
                ydl_opts['progress_hooks'] = [progress_callback]
            
            # دانلود از یوتیوب
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                search_query = track_info['search_query']
                info = ydl.extract_info(f"ytsearch:{search_query}", download=True)
                
                if info and 'entries' in info and info['entries']:
                    downloaded_file = ydl.prepare_filename(info['entries'][0])
                    mp3_file = downloaded_file.replace('.webm', '.mp3').replace('.m4a', '.mp3')
                    
                    # اضافه کردن متادیتا
                    cover_image = None
                    if album_info.get('cover_url'):
                        cover_image = self.download_cover_image(album_info['cover_url'])
                    
                    if os.path.exists(mp3_file):
                        self.add_metadata(mp3_file, track_info, album_info, cover_image)
                    
                    return mp3_file, None
                else:
                    return None, "آهنگ پیدا نشد"
                    
        except Exception as e:
            error_msg = f"خطا در دانلود {track_info['name']}: {str(e)}"
            if error_callback:
                error_callback(track_info['name'], error_msg)
            return None, error_msg

class DownloaderApp:
    def __init__(self):
        self.downloader = AdvancedMusicDownloader()
        self.setup_ui()
        self.current_album = None
        
    def setup_ui(self):
        """ایجاد رابط کاربری"""
        self.window = tk.Tk()
        self.window.title("🎵 دانلودر اسپاتیفای پیشرفته ")
        self.window.geometry("700x600")
        self.window.configure(bg='#f0f0f0')
        
        # استایل‌ها
        style = ttk.Style()
        style.configure('TButton', font=('Arial', 10))
        style.configure('TLabel', font=('Arial', 10))
        
        self.create_widgets()
    
    def create_widgets(self):
        """ایجاد ویجت‌ها"""
        # عنوان
        title_frame = tk.Frame(self.window, bg='#f0f0f0')
        title_frame.pack(pady=20)
        
        tk.Label(title_frame, text="🎵 دانلودر اسپاتیفای پیشرفته", 
                font=("Arial", 18, "bold"), bg='#f0f0f0').pack()
        
        tk.Label(title_frame, text="   ", 
                font=("Arial", 10), bg='#f0f0f0', fg='gray').pack(pady=5)
        
        # بخش لینک اسپاتیفای
        link_frame = tk.Frame(self.window, bg='#f0f0f0')
        link_frame.pack(pady=10, fill='x', padx=20)
        
        tk.Label(link_frame, text="لینک آلبوم اسپاتیفای:", 
                font=("Arial", 11, "bold"), bg='#f0f0f0').pack(anchor='w')
        
        self.entry_url = tk.Entry(link_frame, width=70, font=("Arial", 10))
        self.entry_url.insert(0, "https://open.spotify.com/album/5TNQ53hp55WtBA1H8LYtMw?si=kvsN11vNTUyMr7sKR5V9Tg")
        self.entry_url.pack(pady=5, fill='x')
        
        # بخش تنظیمات
        settings_frame = tk.Frame(self.window, bg='#f0f0f0')
        settings_frame.pack(pady=10, fill='x', padx=20)
        
        # کیفیت
        quality_frame = tk.Frame(settings_frame, bg='#f0f0f0')
        quality_frame.pack(anchor='w')
        
        tk.Label(quality_frame, text="کیفیت صدا:", 
                font=("Arial", 10), bg='#f0f0f0').pack(side='left')
        
        self.quality_var = tk.StringVar(value="192")
        qualities = [("128 kbps", "128"), ("192 kbps", "192"), ("320 kbps", "320")]
        for text, value in qualities:
            tk.Radiobutton(quality_frame, text=text, variable=self.quality_var, 
                          value=value, bg='#f0f0f0').pack(side='left', padx=10)
        
        # متادیتا
        self.metadata_var = tk.BooleanVar(value=True)
        tk.Checkbutton(settings_frame, text="ذخیره اطلاعات آهنگ (متادیتا)", 
                      variable=self.metadata_var, bg='#f0f0f0', 
                      font=("Arial", 10)).pack(anchor='w', pady=5)
        
        # دکمه‌ها
        button_frame = tk.Frame(self.window, bg='#f0f0f0')
        button_frame.pack(pady=10)
        
        self.btn_fetch = ttk.Button(button_frame, text="دریافت اطلاعات آلبوم", 
                                   command=self.fetch_album)
        self.btn_fetch.pack(side='left', padx=5)
        
        self.btn_download = ttk.Button(button_frame, text="شروع دانلود", 
                                      command=self.start_download, state='disabled')
        self.btn_download.pack(side='left', padx=5)
        
        self.btn_folder = ttk.Button(button_frame, text="پوشه دانلود", 
                                    command=self.open_download_folder)
        self.btn_folder.pack(side='left', padx=5)
        
        # نمایش اطلاعات آلبوم
        self.album_info_frame = tk.Frame(self.window, bg='white', relief='solid', bd=1)
        self.album_info_frame.pack(pady=10, fill='x', padx=20)
        
        # لیست آهنگ‌ها
        list_frame = tk.Frame(self.window, bg='#f0f0f0')
        list_frame.pack(pady=10, fill='both', expand=True, padx=20)
        
        tk.Label(list_frame, text="لیست آهنگ‌ها:", 
                font=("Arial", 11, "bold"), bg='#f0f0f0').pack(anchor='w')
        
        # Treeview برای نمایش آهنگ‌ها
        columns = ('number', 'name', 'artist', 'duration', 'status')
        self.tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=8)
        
        self.tree.heading('number', text='شماره')
        self.tree.heading('name', text='نام آهنگ')
        self.tree.heading('artist', text='هنرمند')
        self.tree.heading('duration', text='مدت زمان')
        self.tree.heading('status', text='وضعیت')
        
        self.tree.column('number', width=60)
        self.tree.column('name', width=200)
        self.tree.column('artist', width=150)
        self.tree.column('duration', width=80)
        self.tree.column('status', width=100)
        
        self.tree.pack(fill='both', expand=True, pady=5)
        
        # نوار پیشرفت
        self.progress_frame = tk.Frame(self.window, bg='#f0f0f0')
        self.progress_frame.pack(pady=10, fill='x', padx=20)
        
        self.progress_label = tk.Label(self.progress_frame, text="", 
                                      font=("Arial", 10), bg='#f0f0f0')
        self.progress_label.pack(anchor='w')
        
        self.progress_bar = ttk.Progressbar(self.progress_frame, mode='determinate')
        self.progress_bar.pack(fill='x', pady=5)
        
        # لاگ خطاها
        self.log_text = tk.Text(self.window, height=6, font=("Arial", 9))
        self.log_text.pack(pady=10, fill='x', padx=20)
        self.log_text.insert('1.0', "لاگ خطاها:\n" + "="*50 + "\n")
        self.log_text.config(state='disabled')
    
    def log_error(self, message):
        """ثبت خطا در لاگ"""
        self.log_text.config(state='normal')
        self.log_text.insert('end', f"{message}\n")
        self.log_text.see('end')
        self.log_text.config(state='disabled')
    
    def update_progress_hook(self, d):
        """آپدیت پیشرفت دانلود"""
        if d['status'] == 'downloading':
            percent = d.get('_percent_str', '0%').strip()
            speed = d.get('_speed_str', 'N/A')
            self.progress_label.config(text=f"در حال دانلود: {percent} - سرعت: {speed}")
        elif d['status'] == 'finished':
            self.progress_label.config(text="در حال تبدیل به MP3...")
    
    def fetch_album(self):
        """دریافت اطلاعات آلبوم"""
        url = self.entry_url.get().strip()
        if not url:
            messagebox.showerror("خطا", "لطفا لینک آلبوم را وارد کنید")
            return
        
        self.btn_fetch.config(state='disabled')
        self.progress_label.config(text="در حال دریافت اطلاعات آلبوم...")
        
        # اجرا در ترد جداگانه
        thread = threading.Thread(target=self._fetch_album_thread, args=(url,))
        thread.start()
    
    def _fetch_album_thread(self, url):
        """ترد برای دریافت اطلاعات آلبوم"""
        try:
            album_info, error = self.downloader.get_album_info(url)
            
            if error:
                self.window.after(0, lambda: self.show_error(f"خطا: {error}"))
                return
            
            self.current_album = album_info
            
            # آپدیت UI در ترد اصلی
            self.window.after(0, lambda: self.display_album_info(album_info))
            
        except Exception as e:
            self.window.after(0, lambda: self.show_error(f"خطا در دریافت اطلاعات: {str(e)}"))
    
    def display_album_info(self, album_info):
        """نمایش اطلاعات آلبوم"""
        # پاک کردن فریم اطلاعات
        for widget in self.album_info_frame.winfo_children():
            widget.destroy()
        
        # نمایش اطلاعات آلبوم
        info_text = f"🎵 {album_info['name']} - 👤 {album_info['artist']}"
        info_text += f" - 📅 {album_info['release_date']} - 🎵 {album_info['total_tracks']} آهنگ"
        
        tk.Label(self.album_info_frame, text=info_text, 
                font=("Arial", 11, "bold"), bg='white', wraplength=600).pack(pady=10)
        
        # پاک کردن لیست قبلی
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # اضافه کردن آهنگ‌ها به لیست
        for track in album_info['tracks']:
            # تبدیل مدت زمان به دقیقه:ثانیه
            duration_min = track['duration_ms'] // 60000
            duration_sec = (track['duration_ms'] % 60000) // 1000
            duration_str = f"{duration_min}:{duration_sec:02d}"
            
            self.tree.insert('', 'end', values=(
                track['track_number'],
                track['name'],
                track['artist'],
                duration_str,
                "آماده"
            ))
        
        self.btn_download.config(state='normal')
        self.btn_fetch.config(state='normal')
        self.progress_label.config(text="اطلاعات آلبوم دریافت شد. برای دانلود آماده است.")
    
    def start_download(self):
        """شروع دانلود همه آهنگ‌ها"""
        if not self.current_album:
            messagebox.showerror("خطا", "لطفا ابتدا اطلاعات آلبوم را دریافت کنید")
            return
        
        # اعمال تنظیمات
        self.downloader.quality = self.quality_var.get()
        self.downloader.metadata_enabled = self.metadata_var.get()
        
        self.btn_download.config(state='disabled')
        self.btn_fetch.config(state='disabled')
        
        # اجرا در ترد جداگانه
        thread = threading.Thread(target=self._download_thread)
        thread.start()
    
    def _download_thread(self):
        """ترد برای دانلود آهنگ‌ها"""
        try:
            total_tracks = len(self.current_album['tracks'])
            success_count = 0
            
            for i, track in enumerate(self.current_album['tracks']):
                # آپدیت وضعیت در حال دانلود
                self.window.after(0, lambda idx=i: self.update_track_status(idx, "در حال دانلود..."))
                
                # آپدیت نوار پیشرفت
                progress = (i / total_tracks) * 100
                self.window.after(0, lambda p=progress: self.progress_bar.config(value=p))
                
                # دانلود آهنگ
                result, error = self.downloader.download_track(
                    track, 
                    self.current_album,
                    progress_callback=self.update_progress_hook,
                    error_callback=lambda name, err: self.window.after(0, lambda: self.log_error(f"{name}: {err}"))
                )
                
                if result:
                    self.window.after(0, lambda idx=i: self.update_track_status(idx, "✅ دانلود شد"))
                    success_count += 1
                else:
                    self.window.after(0, lambda idx=i: self.update_track_status(idx, "❌ خطا"))
                    self.window.after(0, lambda: self.log_error(f"خطا در {track['name']}: {error}"))
                
                # آپدیت پیشرفت کلی
                self.window.after(0, lambda: self.progress_label.config(
                    text=f"پیشرفت: {i+1}/{total_tracks} - موفق: {success_count}"
                ))
            
            # پایان دانلود
            self.window.after(0, lambda: self.download_complete(success_count, total_tracks))
            
        except Exception as e:
            self.window.after(0, lambda: self.show_error(f"خطا در دانلود: {str(e)}"))
    
    def update_track_status(self, index, status):
        """آپدیت وضعیت آهنگ در لیست"""
        item = self.tree.get_children()[index]
        current_values = self.tree.item(item)['values']
        current_values[4] = status
        self.tree.item(item, values=current_values)
    
    def download_complete(self, success, total):
        """پایان عملیات دانلود"""
        self.progress_bar.config(value=100)
        self.progress_label.config(text=f"دانلود کامل! {success} از {total} آهنگ با موفقیت دانلود شد.")
        
        self.btn_download.config(state='normal')
        self.btn_fetch.config(state='normal')
        
        messagebox.showinfo("پایان", f"دانلود کامل شد!\n{success} از {total} آهنگ با موفقیت دانلود شد.")
    
    def open_download_folder(self):
        """باز کردن پوشه دانلود"""
        os.startfile(self.downloader.download_path)  # برای ویندوز
    
    def show_error(self, message):
        """نمایش خطا"""
        messagebox.showerror("خطا", message)
        self.btn_fetch.config(state='normal')
        self.btn_download.config(state='normal')
        self.progress_label.config(text="خطا رخ داد")
    
    def run(self):
        """اجرای برنامه"""
        self.window.mainloop()

# اجرای برنامه
if __name__ == "__main__":
    print("🎵 دانلودر اسپاتیفای پیشرفته")
    print("⚠️ توجه: این برنامه فقط برای اهداف آموزشی است")
    
    # بررسی نهایی FFmpeg
    if not FFmpegManager.setup_ffmpeg():
        print("❌ FFmpeg پیدا نشد. لطفا آن را نصب کنید.")
        input("برای خروج Enter بزنید...")
        exit()
    
    app = DownloaderApp()
    app.run()