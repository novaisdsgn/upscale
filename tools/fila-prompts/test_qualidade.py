import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageCms, ImageChops
import ampliar
import upscale_interativo as motor


class TestFidelity(unittest.TestCase):
    def test_uniform_color(self):
        source = Image.new('RGB',(28,34),(200,150,50))
        neural = Image.new('RGB',(84,102),(194,142,61))
        result = motor._restore_tones(source,neural)
        self.assertEqual(result.getextrema(),((200,200),(150,150),(50,50)))

    def test_strip_continuity(self):
        for k in (2,3):
            source = Image.effect_noise((81,413),32).convert('RGB')
            lanczos = Image.Resampling.LANCZOS
            size = tuple(k*n for n in source.size)
            neural = source.resize(size,Image.Resampling.BICUBIC)
            delta = ImageChops.subtract(source,neural.resize(source.size,lanczos),1,128)
            corrected = ImageChops.add(neural,delta.resize(size,Image.Resampling.BICUBIC),1,-128)
            reference = Image.blend(source.resize(size,lanczos),corrected,.75)
            actual = motor._restore_tones(source,neural)
            self.assertIsNone(ImageChops.difference(actual,reference).getbbox())

    def test_profile_and_alpha(self):
        profile = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
        with tempfile.TemporaryDirectory() as td:
            for mode in ('RGB','RGBA'):
                src = Path(td)/'src.png'
                image = Image.new(mode,(20,20),(50,40,80,100) if mode=='RGBA' else (50,40,80))
                image.save(src,icc_profile=profile)
                def predict(config,src,dest,size,informar):
                    image.resize((60,60)).save(dest)
                with patch.object(motor.gpu,'pasta',return_value=Path(td)), \
                     patch.object(motor.gpu,'processar',side_effect=predict), \
                        patch.object(motor,'_restore_tones',wraps=motor._restore_tones) as restore:
                    ok,_=ampliar.upscale_one(src,src,3,fast=True)
                    self.assertTrue(ok)
                    self.assertEqual(restore.call_count,int(mode=='RGB'))
                with Image.open(src) as out:
                    self.assertEqual(out.info['icc_profile'],profile)
                    self.assertEqual(out.size,(60,60))
                    if mode=='RGBA':
                        self.assertEqual(out.getchannel('A').getextrema(),(100,100))
