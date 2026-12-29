import json
from pathlib import Path
from ipaddress import ip_network
from itertools import combinations

resources = json.loads(Path("network.json").read_text())["Resources"]
p = {k: v["Properties"] for k, v in resources.items()}
routes = [v["Properties"] for v in resources.values() if v["Type"] == "AWS::EC2::Route"]
assert len(routes) == 4
assert p["S3"]["ServiceName"] == {"Fn::Sub": "com.amazonaws.${AWS::Region}.s3"}
assert p["S3"]["VpcEndpointType"] == "Gateway"
assert p["S3"]["VpcId"] == {"Ref": "Vpc"}
assert p["Nat0"]["AllocationId"] != p["Nat1"]["AllocationId"]
nets = []
for i in "01":
    for tier in ("Public", "App", "Data"):
        name = tier + i
        net = ip_network(p[name]["CidrBlock"])
        assert net.subnet_of(ip_network(p["Vpc"]["CidrBlock"]))
        assert net.prefixlen == 24
        assert p[name]["VpcId"] == {"Ref": "Vpc"}
        assert p[name]["MapPublicIpOnLaunch"] is False
        assert p[name + "RT"]["VpcId"] == {"Ref": "Vpc"}
        nets.append(net)
        assert p[name]["AvailabilityZone"]["Fn::Select"][0] == int(i)
        assert p[name + "Bind"]["SubnetId"]["Ref"] == name
        assert p[name + "Bind"]["RouteTableId"]["Ref"] == name + "RT"
        attached = [r for r in routes if r["RouteTableId"]["Ref"] == name + "RT"]
        if tier == "Data":
            assert not attached
            continue
        assert len(attached) == 1 and attached[0]["DestinationCidrBlock"] == "0.0.0.0/0"
        if tier == "App":
            assert attached[0]["NatGatewayId"]["Ref"] == "Nat" + i
            assert p["Nat" + i]["SubnetId"]["Ref"] == "Public" + i
        else:
            assert attached[0]["GatewayId"]["Ref"] == "Internet"
assert all(not a.overlaps(b) for a,b in combinations(nets, 2))
assert sorted(r["Ref"] for r in p["S3"]["RouteTableIds"]) == ["App0RT","App1RT"]
print("Six distinct subnets, four defaults, same-zone NAT and app S3 associations verified")
