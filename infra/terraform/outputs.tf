output "audio_bucket_name" {
  value = aws_s3_bucket.audio.bucket
}

output "cloudfront_domain" {
  value = aws_cloudfront_distribution.audio_cdn.domain_name
}

output "backend_iam_user" {
  value = aws_iam_user.backend.name
}
