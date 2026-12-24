# Module 00, Lecture 02: Prepare your computer

*FastAPI in 14 Days · Module 00 · FastAPI 0.166.0 on Python 3.14 · Watch the lecture first, then keep this open while you practise.*

> Prepare Ubuntu 26.04 with Git, Python 3.14, the venv package and curl, and always work in your Linux home folder.

## Key ideas

- Windows: in PowerShell, `wsl --install -d Ubuntu-26.04`, then open **Ubuntu 26.04** from the Start menu.
- Start every terminal with `cd ~`: a path under `/mnt/c` is a Windows folder, slow and unsafe for the project.
- `sudo apt update && sudo apt install -y git python3 python3-venv curl` installs the tools.
- `git config --global user.name 'Your Name'` and `user.email` once; without a value they show the current one.
- `python3 --version` must say 3.14. If not, you're in an older Ubuntu: `wsl -l -v` in PowerShell lists them.

## Commands

```bash
# In Windows PowerShell: wsl --install -d Ubuntu-26.04
pwd
cd ~ && pwd
sudo apt update && sudo apt install -y git python3 python3-venv curl
git config --global user.name
git config --global user.email
git --version; python3 --version; curl --version | head -1
# In Windows PowerShell: wsl -l -v
```

## Validate

```bash
git --version; python3 --version; curl --version | head -1
```

Expected:

```text
git version 2.43.0
Python 3.14.6
curl 8.5.0 (x86_64-pc-linux-gnu) libcurl/8.5.0 OpenSSL/3.0.13 zlib/1.3.1.zlib-ng brotli/1.1.0 zstd/1.5.5 libidn2/2.3.7 libpsl/0.21.2 (+libidn2/2.3.7) libssh/0.10.6/openssl/zlib nghttp2/1.59.0 librtmp/2.3 OpenLDAP/2.6.10
```

## Recap

1. **Why do we run cd ~ before anything else?**
   Because a new terminal may start in a Windows folder, which is slow and breaks things, and we want the Linux home folder.
2. **Why must python three venv be installed?**
   Because on Ubuntu it provides the tool that creates virtual environments, which the setup in the next lecture uses.

## Try it

Open a new terminal, run pwd, then cd ~, then pwd again, and compare the two paths.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
