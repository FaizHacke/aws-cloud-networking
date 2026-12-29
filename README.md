# Two-zone VPC | test the route boundary

The CloudFormation template builds an IPv4 network without workloads. Each column uses the corresponding index from Fn::GetAZs. Use a region with at least two available zones.

| Tier | Zone 0 | Zone 1 | Default destination |
|---|---|---|---|
| Public | 10.42.0.0/24 | 10.42.1.0/24 | Internet gateway |
| App | 10.42.16.0/24 | 10.42.17.0/24 | NAT in the same zone |
| Data | 10.42.32.0/24 | 10.42.33.0/24 | None |

App route tables also use an S3 gateway endpoint for regional S3 traffic. Data subnets have no internet default route. The VPC local route still permits routing between tiers. Attach workload security groups to restrict east-west access. The endpoint does not grant IAM access by itself. No subnet assigns public addresses automatically.

## Review before deployment

Run `python3 check.py` offline. For a negative test in a scratch copy redirect App0Default to Nat1 and confirm the test fails. Restore the original and rerun.

With a configured sandbox account, validate without provisioning using `aws cloudformation validate-template --template-body file://network.json`. Review a CloudFormation change set before deploying. Two NAT gateways and public IPv4 addresses incur charges while provisioned. Data processing and transfer may add costs.

## Failure analysis

If the NAT path in zone 0 fails, App0 loses general outbound access while App1 keeps its own path. The S3 prefix-list route should remain independent. Examine route states, gateway availability and workload egress rules separately. There is no cross-zone automatic reroute in this design.

Record actual subnet IDs from stack outputs and compare each association with the table. After a sandbox exercise remove any dependent workloads, delete the stack and verify both NAT gateways and allocated addresses are gone.

## What the offline check covers

The checker inspects the JSON resource declarations. It checks each tier's subnet, explicit route-table binding, zone selection and default route. It also checks the S3 endpoint's service name and placement. It cannot determine account quotas, available zones or runtime connectivity. The data tier requires a separate workload access policy.
