import io
import json
import unittest
from unittest.mock import patch
import atualizacao


class Atualizacao(unittest.TestCase):
    def test_apenas_estavel_mais_nova(self):
        with patch.object(atualizacao,'VERSION','1.0.5'),patch.object(atualizacao,'build_opener') as client:
            for tag,extra,expected in [('v1.0.10',{},'1.0.10'),('v1.0.5',{},''),('v1.0.4',{},''),
                                       ('v2.0.0',{'draft':True},''),('v2.0.0',{'prerelease':True},''),
                                       ('v1.0.8-beta',{},''),('https://example.org',{},'')]:
                data=json.dumps(dict(tag_name=tag,**extra)).encode()
                client.return_value.open.return_value=io.BytesIO(data)
                self.assertEqual(atualizacao.verificar(),expected)
                req=client.return_value.open.call_args.args[0]
                self.assertEqual(req.full_url,atualizacao.ENDPOINT)
                self.assertIsNone(req.data)

    def test_sem_rede(self):
        with patch.object(atualizacao,'build_opener') as client:
            client.return_value.open.side_effect=TimeoutError()
            self.assertEqual(atualizacao.verificar(),'')
