# Interview Questions (LinkKavach)

## Architecture / System Design
1. Why use SQS between API and worker?
2. Why store results in DynamoDB instead of only returning sync response?
3. How would you prevent duplicate scans for same URL?
4. How would you scale workers when queue grows?

## Security
5. What is SSRF and how did you prevent it?
6. Why is blocking `169.254.169.254` important?
7. Why must redirects and DNS be re-checked?
8. Why run scanner as non-root and in separate node group?
9. Why can we never say a link is "100% safe"?

## DevOps / Kubernetes
10. What does KEDA do in this project?
11. Difference between readiness and liveness probes?
12. Why NetworkPolicies are needed if app already validates URLs?
13. How does Argo Rollouts canary reduce risk?

## Terraform / AWS
14. Why remote state + DynamoDB lock?
15. What are the main cost drivers in this architecture?
16. How does IRSA avoid long-lived AWS keys?

## Observability / Reliability
17. Which SLO would you alert on first?
18. What happens if worker crashes mid-scan?
19. How would you debug "queue depth high but no results"?
20. What would you improve next for production?
