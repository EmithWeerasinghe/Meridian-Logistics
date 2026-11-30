packer {
  required_version = ">= 1.11.0, < 1.12.0"
  required_plugins {
    vmware = {
      source  = "github.com/hashicorp/vmware"
      version = "= 1.0.11"
    }
    vagrant = {
      source  = "github.com/hashicorp/vagrant"
      version = "= 1.1.5"
    }
  }
}

variable "debian_version" {
  type    = string
  default = "12.8"
}

variable "iso_url" {
  type    = string
  default = "https://cdimage.debian.org/cdimage/release/12.8.0/amd64/iso-cd/debian-12.8.0-amd64-netinst.iso"
}

variable "iso_checksum" {
  type    = string
  # Pin before first build: the SHA256SUMS published alongside the ISO above.
  default = "sha256:REPLACE_WITH_PINNED_ISO_SHA256"
}

source "vmware-iso" "debian" {
  vm_name          = "meridian-debian12"
  guest_os_type    = "debian12-64"
  iso_url          = var.iso_url
  iso_checksum     = var.iso_checksum
  cpus             = 2
  memory           = 2048
  disk_size        = 20480
  http_directory   = "http"
  ssh_username     = "vagrant"
  ssh_password     = "vagrant"
  ssh_timeout      = "30m"
  shutdown_command = "echo 'vagrant' | sudo -S shutdown -P now"
  boot_wait        = "5s"
  boot_command = [
    "<esc><wait>",
    "install auto=true priority=critical ",
    "preseed/url=http://{{ .HTTPIP }}:{{ .HTTPPort }}/preseed.cfg ",
    "<enter>"
  ]
}

build {
  sources = ["source.vmware-iso.debian"]

  provisioner "shell" {
    execute_command = "echo 'vagrant' | sudo -S bash '{{ .Path }}'"
    inline = [
      "apt-get update",
      "apt-get install -y --no-install-recommends python3 python3-apt openssh-server sudo",
      "mkdir -p /home/vagrant/.ssh",
      "systemctl enable ssh",
      "apt-get clean",
    ]
  }

  post-processor "vagrant" {
    provider_override = "vmware_desktop"
    output            = "output/meridian-debian12.box"
  }
}
