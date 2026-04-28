variable "aws_region" {
  type    = string
  default = "ap-south-1"
}

variable "audio_bucket_name" {
  type = string
}

variable "admin_cidr" {
  type    = string
  default = "0.0.0.0/0"
}

variable "ec2_ami_id" {
  type = string
}

variable "ec2_instance_type" {
  type    = string
  default = "t3.small"
}

variable "ec2_subnet_id" {
  type = string
}

variable "ec2_key_name" {
  type = string
}
