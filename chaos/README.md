# Chaos scenario: slow endpoint timeout

This is the core intentional failure. The app Lambda timeout starts at one second, while
`GET /slow` sleeps for about two seconds.

1. Deploy `infra/app` with the default one-second timeout.
2. Get the API URL from `terraform output -raw api_url`.
3. Call `GET /slow` several times:

   ```text
   curl -i "$(terraform output -raw api_url)/slow"
   ```

4. Wait for the Lambda `Errors` alarm to enter `ALARM`.
5. Confirm the Healer creates one `[incident]` GitHub issue.
6. Review the proposed diff. Do not apply it blindly.
7. Change `lambda_timeout` to `10` in `infra/app/terraform.tfvars`.
8. Run `terraform plan`, review it, and then `terraform apply` by hand.
9. Call `/slow` again and confirm the alarm returns to `OK`.

Do not run `terraform apply` or `terraform destroy` unless you explicitly intend to
change or remove AWS resources.
