#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
媒体处理工具集
=============
FFmpeg封装：视频拼接、转场、字幕、BGM混音、渲染输出
图片处理：序列帧生成视频
"""

import os
import json
import subprocess
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime


class MediaTools:
    """音视频媒体处理工具（FFmpeg驱动）"""

    def __init__(self, claw_root: Path):
        self.claw_root = claw_root
        self.work_dir = claw_root / "cache_pool" / "media_work"
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir = claw_root / "outputs"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.ffmpeg = self._find_ffmpeg()
        self.ffprobe = self._find_ffprobe()

    def _find_ffmpeg(self) -> Optional[str]:
        """查找ffmpeg"""
        # 先检查PATH
        for cmd in ["ffmpeg", "ffmpeg.exe"]:
            try:
                r = subprocess.run([cmd, "-version"], capture_output=True, timeout=5)
                if r.returncode == 0:
                    return cmd
            except:
                pass
        # 检查U盘runtime
        for candidate in [
            self.claw_root / "runtime" / "bin" / "ffmpeg.exe",
            self.claw_root / "runtime" / "bin" / "ffmpeg",
            self.claw_root / "U3" / "bin" / "ffmpeg.exe",
        ]:
            if candidate.exists():
                return str(candidate)
        return None

    def _find_ffprobe(self) -> Optional[str]:
        """查找ffprobe"""
        for cmd in ["ffprobe", "ffprobe.exe"]:
            try:
                r = subprocess.run([cmd, "-version"], capture_output=True, timeout=5)
                if r.returncode == 0:
                    return cmd
            except:
                pass
        return None

    def ffmpeg_available(self) -> bool:
        """ffmpeg是否可用"""
        return self.ffmpeg is not None

    def _run_ffmpeg(self, args: List[str], timeout: int = 300) -> Dict[str, Any]:
        """执行ffmpeg命令"""
        if not self.ffmpeg:
            return {"success": False, "error": "FFmpeg未找到，视频功能不可用。请安装FFmpeg或放置到runtime/bin/目录"}
        cmd = [self.ffmpeg, "-y"] + args
        try:
            result = subprocess.run(
                cmd,
                cwd=str(self.claw_root),
                capture_output=True,
                text=True,
                timeout=timeout
            )
            return {
                "success": result.returncode == 0,
                "returncode": result.returncode,
                "stdout": result.stdout[-2000:],
                "stderr": result.stderr[-2000:],
                "cmd": " ".join(cmd)
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": f"FFmpeg执行超时({timeout}s)"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def image_to_video(self, image_path: str, duration: float = 3.0,
                       output_path: str = None, resolution: str = "1080x1920",
                       fps: int = 25) -> Dict[str, Any]:
        """
        单张图片生成视频片段（Ken Burns效果可选）
        resolution: 1080x1920 = 竖屏9:16 (短剧推荐), 1920x1080 = 横屏
        """
        if not output_path:
            ts = datetime.now().strftime("%H%M%S_%f")
            output_path = f"cache_pool/media_work/clip_{ts}.mp4"

        full_img = self.claw_root / image_path
        full_out = self.claw_root / output_path
        full_out.parent.mkdir(parents=True, exist_ok=True)

        if not full_img.exists():
            return {"success": False, "error": f"图片不存在: {image_path}"}

        w, h = map(int, resolution.split("x"))

        # 使用zoompan做轻微Ken Burns效果
        args = [
            "-loop", "1",
            "-i", str(full_img),
            "-t", str(duration),
            "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,zoompan=z='min(zoom+0.0005,1.3)':d={int(duration*fps)}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={fps}",
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-r", str(fps),
            "-preset", "fast",
            "-crf", "23",
            str(full_out)
        ]

        result = self._run_ffmpeg(args, timeout=int(duration * 5) + 30)
        if result["success"]:
            result["output_path"] = str(full_out.relative_to(self.claw_root))
            result["duration"] = duration
        return result

    def add_audio_to_video(self, video_path: str, audio_path: str,
                           output_path: str = None, volume: float = 1.0,
                           bgm_path: str = None, bgm_volume: float = 0.2) -> Dict[str, Any]:
        """给视频加配音和BGM"""
        if not output_path:
            base = Path(video_path).stem
            output_path = f"cache_pool/media_work/{base}_audio.mp4"

        full_vid = self.claw_root / video_path
        full_aud = self.claw_root / audio_path
        full_out = self.claw_root / output_path
        full_out.parent.mkdir(parents=True, exist_ok=True)

        args = ["-i", str(full_vid), "-i", str(full_aud)]
        filter_parts = [
            f"[1:a]volume={volume}[voice]"
        ]
        input_idx = 2

        if bgm_path:
            full_bgm = self.claw_root / bgm_path
            if full_bgm.exists():
                args += ["-i", str(full_bgm)]
                # BGM循环并降低音量
                filter_parts.append(f"[{input_idx}:a]aloop=loop=-1:size=2e+09,volume={bgm_volume}[bgm]")
                filter_parts.append(f"[voice][bgm]amix=inputs=2:duration=shortest:dropout_transition=2[aout]")
                audio_map = "[aout]"
            else:
                audio_map = "[voice]"
        else:
            audio_map = "[voice]"

        args += [
            "-filter_complex", ";".join(filter_parts),
            "-map", "0:v", "-map", audio_map,
            "-c:v", "copy",
            "-c:a", "aac",
            "-shortest",
            str(full_out)
        ]

        result = self._run_ffmpeg(args)
        if result["success"]:
            result["output_path"] = str(full_out.relative_to(self.claw_root))
        return result

    def add_subtitles(self, video_path: str, srt_path: str,
                      output_path: str = None, font_size: int = 36,
                      font_color: str = "white", outline_color: str = "black") -> Dict[str, Any]:
        """给视频加字幕（烧录字幕）"""
        if not output_path:
            base = Path(video_path).stem
            output_path = f"cache_pool/media_work/{base}_subtitled.mp4"

        full_vid = self.claw_root / video_path
        full_srt = self.claw_root / srt_path
        full_out = self.claw_root / output_path
        full_out.parent.mkdir(parents=True, exist_ok=True)

        # 字幕样式
        style = (
            f"FontSize={font_size},"
            f"PrimaryColour=&H{self._color_to_ass(font_color)},"
            f"OutlineColour=&H{self._color_to_ass(outline_color)},"
            "BorderStyle=1,Outline=2,Shadow=1,"
            "Alignment=2,MarginV=80"
        )

        # SRT路径需要转义（Windows）
        srt_path_escaped = str(full_srt).replace("\\", "/").replace(":", "\\:")

        args = [
            "-i", str(full_vid),
            "-vf", f"subtitles='{srt_path_escaped}':force_style='{style}'",
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "23",
            "-c:a", "copy",
            str(full_out)
        ]

        result = self._run_ffmpeg(args, timeout=600)
        if result["success"]:
            result["output_path"] = str(full_out.relative_to(self.claw_root))
        return result

    def _color_to_ass(self, color: str) -> str:
        """颜色名转ASS颜色格式（BBGGRR）"""
        colors = {
            "white": "FFFFFF", "black": "000000", "red": "0000FF",
            "yellow": "00FFFF", "green": "00FF00", "blue": "FF0000"
        }
        hex_color = colors.get(color.lower(), "FFFFFF")
        return hex_color  # ASS是BGR，但这里简化

    def concat_videos(self, video_paths: List[str], output_path: str = None,
                      transition: str = "fade", transition_duration: float = 0.5) -> Dict[str, Any]:
        """
        拼接多个视频片段
        transition: fade(淡入淡出), none(硬切)
        """
        if not output_path:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"outputs/drama_{ts}.mp4"

        full_out = self.claw_root / output_path
        full_out.parent.mkdir(parents=True, exist_ok=True)

        if not video_paths:
            return {"success": False, "error": "没有视频片段可拼接"}

        # 验证所有文件存在
        full_paths = []
        for vp in video_paths:
            fp = self.claw_root / vp
            if not fp.exists():
                return {"success": False, "error": f"视频片段不存在: {vp}"}
            full_paths.append(fp)

        if len(full_paths) == 1:
            # 单个文件直接复制
            shutil.copy(str(full_paths[0]), str(full_out))
            return {
                "success": True,
                "output_path": str(full_out.relative_to(self.claw_root)),
                "segments": 1
            }

        # 使用concat demuxer（简单硬切，最快）
        list_file = self.work_dir / f"concat_{datetime.now().strftime('%H%M%S')}.txt"
        with open(list_file, "w", encoding="utf-8") as f:
            for fp in full_paths:
                # 转义单引号
                safe_path = str(fp).replace("'", "'\\''")
                f.write(f"file '{safe_path}'\n")

        args = [
            "-f", "concat", "-safe", "0",
            "-i", str(list_file),
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "23",
            "-c:a", "aac",
            str(full_out)
        ]

        result = self._run_ffmpeg(args, timeout=len(full_paths) * 60)
        if result["success"]:
            result["output_path"] = str(full_out.relative_to(self.claw_root))
            result["segments"] = len(full_paths)
        return result

    def generate_srt(self, subtitles: List[Dict[str, Any]], output_path: str = None) -> Dict[str, Any]:
        """
        生成SRT字幕文件
        subtitles: [{"index": 1, "start": 0.0, "end": 3.5, "text": "台词"}, ...]
        时间单位：秒
        """
        if not output_path:
            ts = datetime.now().strftime("%H%M%S")
            output_path = f"cache_pool/media_work/subtitles_{ts}.srt"

        full_out = self.claw_root / output_path
        full_out.parent.mkdir(parents=True, exist_ok=True)

        def fmt_time(seconds: float) -> str:
            h = int(seconds // 3600)
            m = int((seconds % 3600) // 60)
            s = int(seconds % 60)
            ms = int((seconds % 1) * 1000)
            return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

        lines = []
        for i, sub in enumerate(subtitles, 1):
            idx = sub.get("index", i)
            start = fmt_time(sub.get("start", 0))
            end = fmt_time(sub.get("end", 3))
            text = sub.get("text", "").strip()
            lines.append(f"{idx}")
            lines.append(f"{start} --> {end}")
            lines.append(text)
            lines.append("")

        content = "\n".join(lines)
        full_out.write_text(content, encoding="utf-8")

        return {
            "success": True,
            "path": str(full_out.relative_to(self.claw_root)),
            "count": len(subtitles)
        }

    def get_video_info(self, video_path: str) -> Dict[str, Any]:
        """获取视频信息"""
        if not self.ffprobe:
            return {"success": False, "error": "ffprobe不可用"}
        full_path = self.claw_root / video_path
        if not full_path.exists():
            return {"success": False, "error": "文件不存在"}
        try:
            result = subprocess.run(
                [self.ffprobe, "-v", "quiet", "-print_format", "json",
                 "-show_format", "-show_streams", str(full_path)],
                capture_output=True, text=True, timeout=10
            )
            info = json.loads(result.stdout)
            return {"success": True, "info": info}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def create_thumbnail(self, video_path: str, time_offset: float = 1.0,
                         output_path: str = None, size: str = "320x568") -> Dict[str, Any]:
        """生成视频缩略图"""
        if not output_path:
            base = Path(video_path).stem
            output_path = f"cache_pool/media_work/{base}_thumb.jpg"
        full_out = self.claw_root / output_path
        args = [
            "-ss", str(time_offset),
            "-i", str(self.claw_root / video_path),
            "-vframes", "1",
            "-s", size,
            "-q:v", "2",
            str(full_out)
        ]
        result = self._run_ffmpeg(args, timeout=10)
        if result["success"]:
            result["path"] = str(full_out.relative_to(self.claw_root))
        return result


def register_tools(tb):
    """注册媒体处理工具"""
    mt = MediaTools(tb.claw_root)

    def _fix_path(result, key="output_path"):
        """将绝对路径转为相对路径，添加artifacts"""
        from pathlib import Path
        p = result.get(key) or result.get("path")
        if p:
            try:
                pp = Path(p)
                rel = str(pp.resolve().relative_to(Path(tb.claw_root).resolve())).replace(chr(92), "/")
                result["path"] = rel
                result["artifacts"] = [rel]
            except:
                pass
        return result

    def img_to_video(image_path, duration=5.0, output_path=None, resolution="1080x1920", fps=25):
        """图片转视频（Ken Burns推拉效果）"""
        r = mt.image_to_video(image_path, duration=duration, output_path=output_path, resolution=resolution, fps=fps)
        return _fix_path(r)

    def video_add_audio(video_path, audio_path=None, bgm_path=None, output_path=None, volume=1.0, bgm_volume=0.2):
        """给视频加配音和/或BGM"""
        r = mt.add_audio_to_video(video_path, audio_path, output_path=output_path, volume=volume, bgm_path=bgm_path, bgm_volume=bgm_volume)
        return _fix_path(r)

    def video_add_subtitles(video_path, srt_path, output_path=None, font_size=36, font_color="white", outline_color="black"):
        """烧录SRT字幕到视频"""
        r = mt.add_subtitles(video_path, srt_path, output_path=output_path, font_size=font_size, font_color=font_color, outline_color=outline_color)
        return _fix_path(r)

    def video_concat(video_paths, output_path=None, transition="fade", transition_duration=0.5):
        """拼接多个视频（支持fade淡入淡出）"""
        r = mt.concat_videos(video_paths, output_path=output_path, transition=transition, transition_duration=transition_duration)
        return _fix_path(r)

    def gen_srt(subtitles, output_path=None):
        """生成SRT字幕文件。subtitles: [{"start":0.0,"end":3.5,"text":"台词"}, ...]"""
        r = mt.generate_srt(subtitles, output_path=output_path)
        return _fix_path(r, key="path")

    def video_info(video_path):
        """获取视频元数据（时长、分辨率、编码等）"""
        return mt.get_video_info(video_path)

    def video_thumbnail(video_path, time_offset=1.0, output_path=None, size="320x568"):
        """生成视频缩略图"""
        r = mt.create_thumbnail(video_path, time_offset=time_offset, output_path=output_path, size=size)
        return _fix_path(r)

    tb.register("img_to_video", img_to_video, "Convert image to video with Ken Burns effect (requires ffmpeg)",
                {"image_path": {"type": "string", "description": "Input image path"},
                 "duration": {"type": "number", "description": "Video duration in seconds (default 5)"},
                 "output_path": {"type": "string", "description": "Output video path (optional)"},
                 "resolution": {"type": "string", "description": "Resolution: 1080x1920/1920x1080/1280x720"},
                 "fps": {"type": "integer", "description": "Frames per second (default 25)"}})
    tb.register("video_add_audio", video_add_audio, "Add voiceover and/or BGM to video (requires ffmpeg)",
                {"video_path": {"type": "string", "description": "Input video path"},
                 "audio_path": {"type": "string", "description": "Voiceover audio path (optional)"},
                 "bgm_path": {"type": "string", "description": "Background music path (optional)"},
                 "output_path": {"type": "string", "description": "Output path (optional)"},
                 "volume": {"type": "number", "description": "Voiceover volume (0-1, default 1.0)"},
                 "bgm_volume": {"type": "number", "description": "BGM volume (0-1, default 0.2)"}})
    tb.register("video_add_subtitles", video_add_subtitles, "Burn SRT subtitles into video (requires ffmpeg)",
                {"video_path": {"type": "string", "description": "Input video path"},
                 "srt_path": {"type": "string", "description": "SRT subtitle file path"},
                 "output_path": {"type": "string", "description": "Output path (optional)"},
                 "font_size": {"type": "integer", "description": "Font size in pixels (default 36)"},
                 "font_color": {"type": "string", "description": "Font color (default white)"},
                 "outline_color": {"type": "string", "description": "Outline color (default black)"}})
    tb.register("video_concat", video_concat, "Concatenate multiple videos with optional fade transition (requires ffmpeg)",
                {"video_paths": {"type": "array", "description": "List of video file paths to concatenate"},
                 "output_path": {"type": "string", "description": "Output path (optional)"},
                 "transition": {"type": "string", "description": "Transition: fade/none (default fade)"},
                 "transition_duration": {"type": "number", "description": "Fade duration in seconds (default 0.5)"}})
    tb.register("gen_srt", gen_srt, "Generate SRT subtitle file from segments",
                {"subtitles": {"type": "array", "description": "List of {start,end,text} dicts (times in seconds)"},
                 "output_path": {"type": "string", "description": "Output SRT path (optional)"}})
    tb.register("video_info", video_info, "Get video file metadata (duration, resolution, codec)",
                {"video_path": {"type": "string", "description": "Video file path"}})
    tb.register("video_thumbnail", video_thumbnail, "Generate thumbnail image from video (requires ffmpeg)",
                {"video_path": {"type": "string", "description": "Video file path"},
                 "time_offset": {"type": "number", "description": "Timestamp in seconds (default 1.0)"},
                 "output_path": {"type": "string", "description": "Output image path (optional)"},
                 "size": {"type": "string", "description": "Thumbnail size WxH (default 320x568)"}})
    return mt
