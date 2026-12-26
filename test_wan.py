import unittest
from wan_lab import load,validate,route,generate
class Tests(unittest.TestCase):
    def setUp(self):self.m=load()
    def test_normal(self):self.assertEqual(route(self.m,"HQ","BRANCH-A"),(10,("HQ","BRANCH-A")))
    def test_branch_path(self):self.assertEqual(route(self.m,"BRANCH-A","BRANCH-B"),(20,("BRANCH-A","HQ","BRANCH-B")))
    def test_failover(self):self.assertEqual(route(self.m,"HQ","BRANCH-A",["HQ-A"]),(40,("HQ","BRANCH-B","BRANCH-A")))
    def test_isolation(self):self.assertIsNone(route(self.m,"HQ","BRANCH-A",["HQ-A","A-B"]))
    def test_recovery(self):
        self.assertIsNone(route(self.m,"HQ","BRANCH-A",["HQ-A","A-B"]))
        self.assertEqual(route(self.m,"HQ","BRANCH-A"),(10,("HQ","BRANCH-A")))
    def test_overlap(self):
        self.m["links"][1]["subnet"]=self.m["links"][0]["subnet"]
        with self.assertRaises(ValueError):validate(self.m)
    def test_port(self):
        self.m["links"][1]["a_port"]="GigabitEthernet0/1"
        with self.assertRaises(ValueError):validate(self.m)
    def test_cost(self):
        self.m["links"][0]["cost"]=0
        with self.assertRaises(ValueError):validate(self.m)
    def test_ios(self):
        c=generate(self.m)
        self.assertIn("router-id 10.255.0.1",c["HQ.txt"])
        self.assertIn("network 10.60.100.0 0.0.0.3 area 0",c["HQ.txt"])
        self.assertIn("passive-interface default",c["BRANCH-A.txt"])
        self.assertIn("ip ospf cost 30",c["BRANCH-B.txt"])
        self.assertNotIn("no passive-interface GigabitEthernet0/0",c["HQ.txt"])
if __name__=="__main__":unittest.main()
