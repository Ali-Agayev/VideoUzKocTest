"""
Voice Service - Zero-Shot Voice Cloning using OpenVoice V2
"""
import os
import sys
import torch
import gc

# Add OpenVoice to path
OV_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "utils", "openvoice_src")
if OV_PATH not in sys.path:
    sys.path.append(OV_PATH)

class VoiceService:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.converter = None
        self.checkpoint_dir = os.path.join(OV_PATH, "checkpoints_v2")
        self.device = "cuda" if torch.cuda.is_available() else "cpu"

    def _init_model(self):
        """Lazy load OpenVoice V2 components"""
        if self.converter is not None:
            return
            
        print(f"[INFO] OpenVoice V2 yuklenir...")
        try:
            from openvoice.api import ToneColorConverter
            
            config_path = os.path.join(self.checkpoint_dir, "converter", "config.json")
            ckpt_path = os.path.join(self.checkpoint_dir, "converter", "checkpoint.pth")
            
            # Note: Disable watermark to avoid wavmark dependency
            self.converter = ToneColorConverter(config_path, device=self.device, enable_watermark=False)
            self.converter.load_ckpt(ckpt_path)
            
            # Load default speaker embedding (English/Neutral base)
            # OpenVoice V2 needs a base SE to convert FROM
            base_se_path = os.path.join(self.checkpoint_dir, "base_speakers", "ses", "en-newest.pth")
            self.base_se = torch.load(base_se_path, map_location=self.device)
            
            print(f"[SUCCESS] VoiceService (OpenVoice V2) hazirdir.")
        except Exception as e:
            print(f"[ERROR] VoiceService load error: {e}")
            raise e

    def convert_voice(self, source_audio_path: str, target_speaker_wav: str, output_path: str):
        """
        source_audio_path: The audio containing the SPEECH (e.g. from Video 2) - Should be clean speech
        target_speaker_wav: The audio containing the VOICE TONE (e.g. from Video 1)
        output_path: Where to save the converted audio
        """
        self._init_model()
        
        print(f"[INFO] Ses klonlanir (OpenVoice V2)...")
        print(f"  - Speech Source: {source_audio_path}")
        print(f"  - Voice Pattern: {target_speaker_wav}")
        
        try:
            if not os.path.exists(source_audio_path):
                raise FileNotFoundError(f"Source speech audio tapilmadi: {source_audio_path}")
            if not os.path.exists(target_speaker_wav):
                raise FileNotFoundError(f"Target voice pattern audio tapilmadi: {target_speaker_wav}")

            # 1. Extract SE from target
            print(f"[DEBUG] SE extractor isə düşür...")
            target_se = self.converter.extract_se(target_speaker_wav)
            print(f"[DEBUG] SE çıxarıldı. Convert başlayır...")
            
            # 2. Convert
            # tau=0.3 is default for good similarity vs quality
            self.converter.convert(
                audio_src_path=source_audio_path,
                src_se=self.base_se,
                tgt_se=target_se,
                output_path=output_path,
                tau=0.3
            )
            
            if os.path.exists(output_path):
                # Verify output isn't empty
                size = os.path.getsize(output_path)
                print(f"[SUCCESS] Ses klonlama tamamlandi: {output_path} (Size: {size} bytes)")
            else:
                print(f"[ERROR] Voice conversion failed: Output file was not created.")
                
            return output_path
        except Exception as e:
            print(f"[ERROR] Voice conversion failed: {e}")
            import traceback
            traceback.print_exc()
            raise e

    def unload(self):
        """Free GPU memory"""
        if self.converter:
            print("[INFO] VoiceService (OpenVoice V2) yaddasdan silinir...")
            del self.converter
            self.converter = None
            if hasattr(self, 'base_se'):
                del self.base_se
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            gc.collect()

voice_service = VoiceService()
