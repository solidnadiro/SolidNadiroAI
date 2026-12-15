"""Otomatik üretildi: scripts/bench/make_fewshot.py (SolidWorks'te doğrulanmış parçalar)."""
EXAMPLES = [
 {
  "name": "plaka_delikli",
  "title": "plate with a center hole and 4 corner holes",
  "describe": "• Ek blok 120x80x10 @ 0,0,5\n• Delik Ø30 (Z ekseni, 12 boy) @ 0,0\n• Delik Ø10 (Z ekseni, 12 boy) @ -45,-25\n• Delik Ø10 (Z ekseni, 12 boy) @ -45,25\n• Delik Ø10 (Z ekseni, 12 boy) @ 45,-25\n• Delik Ø10 (Z ekseni, 12 boy) @ 45,25\nDış ölçü: 120 x 80 x 10 mm",
  "json": {
   "object": "plate with a center hole and 4 corner holes",
   "features": [
    {
     "op": "box",
     "mode": "add",
     "min": [
      -60,
      -40,
      0
     ],
     "max": [
      60,
      40,
      10
     ]
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      0,
      0,
      0
     ],
     "d": 30,
     "from": -1,
     "to": 11
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      -45,
      -25,
      0
     ],
     "d": 10,
     "from": -1,
     "to": 11
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      -45,
      25,
      0
     ],
     "d": 10,
     "from": -1,
     "to": 11
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      45,
      -25,
      0
     ],
     "d": 10,
     "from": -1,
     "to": 11
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      45,
      25,
      0
     ],
     "d": 10,
     "from": -1,
     "to": 11
    }
   ]
  }
 },
 {
  "name": "l_braket",
  "title": "L bracket with two base holes",
  "describe": "• Ek blok 80x60x8 @ 0,0,4\n• Ek blok 80x8x50 @ 0,26,25\n• Delik Ø10 (Z ekseni, 10 boy) @ -20,0\n• Delik Ø10 (Z ekseni, 10 boy) @ 20,0\nDış ölçü: 80 x 60 x 50 mm",
  "json": {
   "object": "L bracket with two base holes",
   "features": [
    {
     "op": "box",
     "mode": "add",
     "min": [
      -40,
      -30,
      0
     ],
     "max": [
      40,
      30,
      8
     ]
    },
    {
     "op": "box",
     "mode": "add",
     "min": [
      -40,
      22,
      0
     ],
     "max": [
      40,
      30,
      50
     ]
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      -20,
      0,
      0
     ],
     "d": 10,
     "from": -1,
     "to": 9
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      20,
      0,
      0
     ],
     "d": 10,
     "from": -1,
     "to": 9
    }
   ]
  }
 },
 {
  "name": "u_kanal",
  "title": "U channel",
  "describe": "• Ek blok 100x60x40 @ 0,0,20\n• Kesim 102x40x33 @ 0,0,24.5\nDış ölçü: 100 x 60 x 40 mm",
  "json": {
   "object": "U channel",
   "features": [
    {
     "op": "box",
     "mode": "add",
     "min": [
      -50,
      -30,
      0
     ],
     "max": [
      50,
      30,
      40
     ]
    },
    {
     "op": "box",
     "mode": "cut",
     "min": [
      -51,
      -20,
      8
     ],
     "max": [
      51,
      20,
      41
     ]
    }
   ]
  }
 },
 {
  "name": "kanal_baglanti",
  "title": "link plate with two round ends and holes",
  "describe": "• Ek blok 90x30x10 @ 0,0,5\n• Silindir Ø30 (Z ekseni, 10 boy) @ -45,0\n• Silindir Ø30 (Z ekseni, 10 boy) @ 45,0\n• Delik Ø12 (Z ekseni, 12 boy) @ -45,0\n• Delik Ø12 (Z ekseni, 12 boy) @ 45,0\nDış ölçü: 120 x 30 x 10 mm",
  "json": {
   "object": "link plate with two round ends and holes",
   "features": [
    {
     "op": "box",
     "mode": "add",
     "min": [
      -45,
      -15,
      0
     ],
     "max": [
      45,
      15,
      10
     ]
    },
    {
     "op": "cyl",
     "mode": "add",
     "axis": "z",
     "c": [
      -45,
      0,
      0
     ],
     "d": 30,
     "from": 0,
     "to": 10
    },
    {
     "op": "cyl",
     "mode": "add",
     "axis": "z",
     "c": [
      45,
      0,
      0
     ],
     "d": 30,
     "from": 0,
     "to": 10
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      -45,
      0,
      0
     ],
     "d": 12,
     "from": -1,
     "to": 11
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      45,
      0,
      0
     ],
     "d": 12,
     "from": -1,
     "to": 11
    }
   ]
  }
 },
 {
  "name": "kademeli_blok",
  "title": "stepped block",
  "describe": "• Ek blok 100x50x20 @ 0,0,10\n• Ek blok 40x50x25 @ 30,0,32.5\nDış ölçü: 100 x 50 x 45 mm",
  "json": {
   "object": "stepped block",
   "features": [
    {
     "op": "box",
     "mode": "add",
     "min": [
      -50,
      -25,
      0
     ],
     "max": [
      50,
      25,
      20
     ]
    },
    {
     "op": "box",
     "mode": "add",
     "min": [
      10,
      -25,
      20
     ],
     "max": [
      50,
      25,
      45
     ]
    }
   ]
  }
 },
 {
  "name": "flans",
  "title": "round flange with center bore and 6 bolt holes",
  "describe": "• Silindir Ø100 (Z ekseni, 12 boy) @ 0,0\n• Delik Ø40 (Z ekseni, 14 boy) @ 0,0\n• Delik Ø10 (Z ekseni, 14 boy) @ 40,0\n• Delik Ø10 (Z ekseni, 14 boy) @ 20,34.641\n• Delik Ø10 (Z ekseni, 14 boy) @ -20,34.641\n• Delik Ø10 (Z ekseni, 14 boy) @ -40,4.89859e-15\n• Delik Ø10 (Z ekseni, 14 boy) @ -20,-34.641\n• Delik Ø10 (Z ekseni, 14 boy) @ 20,-34.641\nDış ölçü: 100 x 100 x 12 mm",
  "json": {
   "object": "round flange with center bore and 6 bolt holes",
   "features": [
    {
     "op": "cyl",
     "mode": "add",
     "axis": "z",
     "c": [
      0,
      0,
      0
     ],
     "d": 100,
     "from": 0,
     "to": 12
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      0,
      0,
      0
     ],
     "d": 40,
     "from": -1,
     "to": 13
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      40.0,
      0.0,
      0
     ],
     "d": 10,
     "from": -1,
     "to": 13
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      20.000000000000004,
      34.64101615137754,
      0
     ],
     "d": 10,
     "from": -1,
     "to": 13
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      -19.999999999999993,
      34.64101615137755,
      0
     ],
     "d": 10,
     "from": -1,
     "to": 13
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      -40.0,
      4.898587196589413e-15,
      0
     ],
     "d": 10,
     "from": -1,
     "to": 13
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      -20.000000000000018,
      -34.64101615137754,
      0
     ],
     "d": 10,
     "from": -1,
     "to": 13
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      20.000000000000004,
      -34.64101615137754,
      0
     ],
     "d": 10,
     "from": -1,
     "to": 13
    }
   ]
  }
 },
 {
  "name": "kol",
  "title": "connecting lever: two bosses joined by a thinner web",
  "describe": "• Silindir Ø50 (Z ekseni, 20 boy) @ -45,0\n• Silindir Ø36 (Z ekseni, 20 boy) @ 45,0\n• Ek blok 60x20x10 @ 0,0,10\n• Delik Ø20 (Z ekseni, 22 boy) @ -45,0\n• Delik Ø14 (Z ekseni, 22 boy) @ 45,0\nDış ölçü: 133 x 50 x 20 mm",
  "json": {
   "object": "connecting lever: two bosses joined by a thinner web",
   "features": [
    {
     "op": "cyl",
     "mode": "add",
     "axis": "z",
     "c": [
      -45,
      0,
      0
     ],
     "d": 50,
     "from": 0,
     "to": 20
    },
    {
     "op": "cyl",
     "mode": "add",
     "axis": "z",
     "c": [
      45,
      0,
      0
     ],
     "d": 36,
     "from": 0,
     "to": 20
    },
    {
     "op": "box",
     "mode": "add",
     "min": [
      -30,
      -10,
      5
     ],
     "max": [
      30,
      10,
      15
     ]
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      -45,
      0,
      0
     ],
     "d": 20,
     "from": -1,
     "to": 21
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      45,
      0,
      0
     ],
     "d": 14,
     "from": -1,
     "to": 21
    }
   ]
  }
 },
 {
  "name": "cepli_plaka",
  "title": "plate with a rectangular pocket",
  "describe": "• Ek blok 120x80x20 @ 0,0,10\n• Kesim 60x40x11 @ 0,0,15.5\nDış ölçü: 120 x 80 x 20 mm",
  "json": {
   "object": "plate with a rectangular pocket",
   "features": [
    {
     "op": "box",
     "mode": "add",
     "min": [
      -60,
      -40,
      0
     ],
     "max": [
      60,
      40,
      20
     ]
    },
    {
     "op": "box",
     "mode": "cut",
     "min": [
      -30,
      -20,
      10
     ],
     "max": [
      30,
      20,
      21
     ]
    }
   ]
  }
 },
 {
  "name": "capraz_delikli",
  "title": "block with a cross hole through the side",
  "describe": "• Ek blok 60x40x40 @ 0,0,20\n• Delik Ø16 (X ekseni, 62 boy) @ 0,20\nDış ölçü: 60 x 40 x 40 mm",
  "json": {
   "object": "block with a cross hole through the side",
   "features": [
    {
     "op": "box",
     "mode": "add",
     "min": [
      -30,
      -20,
      0
     ],
     "max": [
      30,
      20,
      40
     ]
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "x",
     "c": [
      0,
      0,
      20
     ],
     "d": 16,
     "from": -31,
     "to": 31
    }
   ]
  }
 },
 {
  "name": "mil",
  "title": "stepped shaft (turned)",
  "describe": "• Silindir Ø40 (Z ekseni, 20 boy) @ 0,0\n• Silindir Ø30 (Z ekseni, 50 boy) @ 0,0\n• Silindir Ø20 (Z ekseni, 30 boy) @ 0,0\nDış ölçü: 40 x 40 x 100 mm",
  "json": {
   "object": "stepped shaft (turned)",
   "features": [
    {
     "op": "cyl",
     "mode": "add",
     "axis": "z",
     "c": [
      0,
      0,
      0
     ],
     "d": 40,
     "from": 0,
     "to": 20
    },
    {
     "op": "cyl",
     "mode": "add",
     "axis": "z",
     "c": [
      0,
      0,
      0
     ],
     "d": 30,
     "from": 20,
     "to": 70
    },
    {
     "op": "cyl",
     "mode": "add",
     "axis": "z",
     "c": [
      0,
      0,
      0
     ],
     "d": 20,
     "from": 70,
     "to": 100
    }
   ]
  }
 },
 {
  "name": "burc",
  "title": "flanged bushing with through bore (turned)",
  "describe": "• Silindir Ø50 (Z ekseni, 15 boy) @ 0,0\n• Silindir Ø35 (Z ekseni, 30 boy) @ 0,0\n• Delik Ø16 (Z ekseni, 47 boy) @ 0,0\nDış ölçü: 50 x 50 x 45 mm",
  "json": {
   "object": "flanged bushing with through bore (turned)",
   "features": [
    {
     "op": "cyl",
     "mode": "add",
     "axis": "z",
     "c": [
      0,
      0,
      0
     ],
     "d": 50,
     "from": 0,
     "to": 15
    },
    {
     "op": "cyl",
     "mode": "add",
     "axis": "z",
     "c": [
      0,
      0,
      0
     ],
     "d": 35,
     "from": 15,
     "to": 45
    },
    {
     "op": "cyl",
     "mode": "cut",
     "axis": "z",
     "c": [
      0,
      0,
      0
     ],
     "d": 16,
     "from": -1,
     "to": 46
    }
   ]
  }
 },
 {
  "name": "t_profil",
  "title": "T profile bar",
  "describe": "• Ek blok 100x20x30 @ 0,0,15\n• Ek blok 100x60x10 @ 0,0,35\nDış ölçü: 100 x 60 x 40 mm",
  "json": {
   "object": "T profile bar",
   "features": [
    {
     "op": "box",
     "mode": "add",
     "min": [
      -50,
      -10,
      0
     ],
     "max": [
      50,
      10,
      30
     ]
    },
    {
     "op": "box",
     "mode": "add",
     "min": [
      -50,
      -30,
      30
     ],
     "max": [
      50,
      30,
      40
     ]
    }
   ]
  }
 }
]
