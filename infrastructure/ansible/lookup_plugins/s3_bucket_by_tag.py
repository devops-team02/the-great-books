import re

import boto3
from ansible.errors import AnsibleError
from ansible.plugins.lookup import LookupBase
from botocore.exceptions import BotoCoreError, ClientError


class LookupModule(LookupBase):
    def run(self, terms, variables=None, **kwargs):
        if len(terms) != 2:
            raise AnsibleError(
                "s3_bucket_by_tag requires a tag key and tag value"
            )

        region = kwargs.get("region")
        if not region:
            raise AnsibleError("s3_bucket_by_tag requires a region")

        tag_key, tag_value = terms
        client = boto3.client("resourcegroupstaggingapi", region_name=region)

        try:
            pages = client.get_paginator("get_resources").paginate(
                ResourceTypeFilters=["s3:bucket"],
                TagFilters=[
                    {"Key": str(tag_key), "Values": [str(tag_value)]}
                ],
            )
            bucket_arns = [
                resource["ResourceARN"]
                for page in pages
                for resource in page["ResourceTagMappingList"]
            ]
        except (BotoCoreError, ClientError) as exc:
            raise AnsibleError(
                "Could not find S3 buckets tagged "
                f"{tag_key}={tag_value} in {region}: {exc}"
            ) from exc

        if len(bucket_arns) != 1:
            raise AnsibleError(
                f"Expected one S3 bucket tagged {tag_key}={tag_value} "
                f"in {region}, found {len(bucket_arns)}"
            )

        match = re.fullmatch(r"arn:[^:]+:s3:::(.+)", bucket_arns[0])
        if not match:
            raise AnsibleError(
                f"Unexpected S3 bucket ARN returned by AWS: {bucket_arns[0]}"
            )

        return [match.group(1)]
