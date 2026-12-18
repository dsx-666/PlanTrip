import torch
from torch import tensor, Tensor


def similarity(target:Tensor, other:Tensor):
    """
    计算向量相似度
    :param target 形状 1*n
    :param other 形状 m*n
    """
    if target.dtype != torch.float32:
        target = target.float()
    if other.dtype != torch.float32:
        other = other.float()
    temp = torch.mm(target, other.t())
    # temp形状为1*m
    # torch.norm(other,dim = 1) 形状为1*m
    return temp / (torch.norm(target,dim = 1) * torch.norm(other, dim=1))



