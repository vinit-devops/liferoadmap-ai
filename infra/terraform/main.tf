terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.82"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

resource "aws_s3_bucket" "audio" {
  bucket = var.audio_bucket_name
}

resource "aws_s3_bucket_public_access_block" "audio" {
  bucket                  = aws_s3_bucket.audio.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_lifecycle_configuration" "audio" {
  bucket = aws_s3_bucket.audio.id
  rule {
    id     = "expire-tts-7d"
    status = "Enabled"
    filter {
      prefix = "tts/"
    }
    expiration {
      days = 7
    }
  }
}

resource "aws_cloudfront_origin_access_control" "oac" {
  name                              = "lifemap-audio-oac"
  description                       = "OAC for LifeMap audio bucket"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

resource "aws_cloudfront_distribution" "audio_cdn" {
  enabled             = true
  default_root_object = ""

  origin {
    domain_name              = aws_s3_bucket.audio.bucket_regional_domain_name
    origin_id                = "lifemap-audio-origin"
    origin_access_control_id = aws_cloudfront_origin_access_control.oac.id
  }

  default_cache_behavior {
    allowed_methods  = ["GET", "HEAD", "OPTIONS"]
    cached_methods   = ["GET", "HEAD"]
    target_origin_id = "lifemap-audio-origin"

    viewer_protocol_policy = "redirect-to-https"
    compress               = true

    forwarded_values {
      query_string = false
      cookies {
        forward = "none"
      }
    }
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    cloudfront_default_certificate = true
  }
}

data "aws_iam_policy_document" "audio_access" {
  statement {
    actions   = ["s3:GetObject", "s3:PutObject", "s3:ListBucket"]
    resources = [aws_s3_bucket.audio.arn, "${aws_s3_bucket.audio.arn}/*"]
  }
  statement {
    actions = ["cloudwatch:PutMetricData"]
    resources = ["*"]
  }
}

resource "aws_iam_user" "backend" {
  name = "lifemap-backend"
}

resource "aws_iam_user_policy" "backend_policy" {
  name   = "lifemap-backend-policy"
  user   = aws_iam_user.backend.name
  policy = data.aws_iam_policy_document.audio_access.json
}

resource "aws_cloudwatch_log_group" "backend" {
  name              = "/lifemap/backend"
  retention_in_days = 14
}

resource "aws_cloudwatch_metric_alarm" "voice_loop_latency" {
  alarm_name          = "lifemap-voice-loop-p95-over-3000ms"
  namespace           = "LifeMap/Voice"
  metric_name         = "total_loop_ms"
  statistic           = "p95"
  period              = 60
  evaluation_periods  = 5
  threshold           = 3000
  comparison_operator = "GreaterThanThreshold"
}

resource "aws_cloudwatch_metric_alarm" "voice_pipeline_errors" {
  alarm_name          = "lifemap-voice-pipeline-errors"
  namespace           = "LifeMap/Voice"
  metric_name         = "voice_pipeline_errors"
  statistic           = "Sum"
  period              = 60
  evaluation_periods  = 1
  threshold           = 5
  comparison_operator = "GreaterThanOrEqualToThreshold"
}

resource "aws_security_group" "ec2_sg" {
  name        = "lifemap-ec2-sg"
  description = "Allow SSH, HTTP, HTTPS"
  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = [var.admin_cidr]
  }
  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_instance" "backend" {
  ami                    = var.ec2_ami_id
  instance_type          = var.ec2_instance_type
  subnet_id              = var.ec2_subnet_id
  vpc_security_group_ids = [aws_security_group.ec2_sg.id]
  key_name               = var.ec2_key_name

  tags = {
    Name = "lifemap-backend"
  }
}
