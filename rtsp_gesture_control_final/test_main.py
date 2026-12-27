import json, unittest
from unittest.mock import MagicMock, patch
from main import Gate, url, cameras_from, event_data, publish, permitted

class Tests(unittest.TestCase):
    def test_escape(self):
        self.assertEqual(url(dict(rtsp_url='rtsp://camera/stream',username='u',password='a@#')), 'rtsp://u:a%40%23@camera/stream')
    def test_inline_login_rejected(self):
        with self.assertRaises(ValueError): url(dict(rtsp_url='rtsp://u:p@camera/stream'))
    def test_unique_camera(self):
        row=dict(id='tamu',rtsp_url='rtsp://camera/stream')
        with self.assertRaises(ValueError): cameras_from([row,row])
    def test_independent_cameras(self):
        self.assertTrue(Gate(1,2).accept('Open_Palm',True,1))
        self.assertTrue(Gate(1,2).accept('Open_Palm',True,1))
    def test_hold(self):
        g=Gate(1,2); self.assertTrue(g.accept('Open_Palm',True,1))
        for t in (1.5,2,2.5,3,3.5): self.assertFalse(g.accept('Open_Palm',True,t))
        g.accept(None,True,3.6); self.assertFalse(g.accept('Open_Palm',True,3.8))
        g.accept(None,True,4); g.accept(None,True,4.8); self.assertTrue(g.accept('Open_Palm',True,5))
    def test_face_gate(self):
        self.assertFalse(permitted(True,None)); self.assertFalse(permitted(True,.59)); self.assertTrue(permitted(True,.60)); self.assertTrue(permitted(False,None))
        g=Gate(2,2); self.assertFalse(g.accept('Open_Palm',True,1)); self.assertFalse(g.accept('Open_Palm',False,1.1)); self.assertFalse(g.accept('Open_Palm',True,1.2)); self.assertTrue(g.accept('Open_Palm',True,1.3))
    def test_event_contract(self):
        data=event_data(dict(id='tamu',room='Ruang Tamu'),'Open_Palm')
        with patch.dict('os.environ',{'SUPERVISOR_TOKEN':'fake'}),patch('main.build_opener') as builder:
            cm=MagicMock(); cm.__enter__.return_value.status=200
            builder.return_value.open.return_value=cm
            self.assertEqual(publish(data),200)
            req=builder.return_value.open.call_args.args[0]
            self.assertEqual(req.full_url,'http://supervisor/core/api/events/rtsp_gesture_detected')
            self.assertEqual(req.get_method(),'POST'); self.assertEqual(req.headers['Authorization'],'Bearer fake')
            self.assertEqual(json.loads(req.data),dict(camera_id='tamu',room='Ruang Tamu',gesture='Open_Palm'))
