import json
import unittest
from intelligence.event_packs import audit

HEADER=b"index,match_id,period,duration,team_in_possession_id,team_in_possession_phase_type\n"

class EventPackTests(unittest.TestCase):
    def test_wyscout_bins_and_hash(self):
        def event(i,x,y):
            return {"id":i,"matchId":1,"eventId":10,"positions":[{"x":x,"y":y}]}
        values=[event(1,0,0),event(2,100,100),event(3,25,50),{"id":4,"matchId":1,"eventId":8}]
        raw=json.dumps(values).encode()
        out=audit("wyscout",raw)
        self.assertEqual(out["shot_family_10"],3)
        self.assertEqual(out["shot_origin_grid_yx_4x4"][3][3],1)
        self.assertEqual(out["shot_origin_grid_yx_4x4"][2][1],1)
        self.assertEqual(len(out["input_sha256"]),64)
        self.assertEqual(sum(sum(row) for row in out["shot_origin_grid_yx_4x4"]),3)
        with self.assertRaises(ValueError):
            audit("wyscout",json.dumps([event(1,101,0)]).encode())
        with self.assertRaises(ValueError):
            audit("wyscout",json.dumps(values+[values[0]]).encode())

    def test_skillcorner_grouping(self):
        out=audit("skillcorner",HEADER+b"0,35,1,1.2,12,create\n1,35,1,2.1,12,finish\n")
        self.assertEqual(out["phase_seconds_by_type"],{"create":1.2,"finish":2.1})
        for row in (b"0,35,1,nan,12,create\n",b"0,35,1,1,12,create,a\n",b"0,35,1,1,12,create\n0,35,1,1,12,create\n"):
            with self.subTest(row=row), self.assertRaises(ValueError):
                audit("skillcorner",HEADER+row)
